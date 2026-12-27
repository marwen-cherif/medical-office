"""Backend de services (sidecar) de l'UI React — facade HTTP localhost.

Ce module expose une **facade de services** FastAPI : une opération par cas d'usage
de l'interface, qui **reutilise le moteur existant** (`src/` + `crm/` hors `app.py`)
**sans modifier ses signatures publiques**. Aucune regle metier n'est reimplementee
ici : les routes ne font qu'appeler `crm/repo.py`, `crm/templates.py`,
`crm/printing.py`, etc. et serialiser le resultat en JSON.

Perimetre : la facade couvre desormais **tous les ecrans** du CRM. Les routes de
**Parametrage** (modeles de documents, modeles d'email, imprimante, catalogue
d'actes) sont definies dans ce module ; les autres domaines (Patients & fiche,
clinique/plans/actes, Documents & generation, Finances, Prestataires, Travaux/jobs,
Tableau de bord) sont portes par les routeurs `crm/routers/*`, inclus en bas de ce
module via `register_all(app)`.

Invariants preserves (cf. CLAUDE.md), tous portes par le backend Python inchange :
  - Windows + Word COM pour la generation (hors perimetre du pilote, mais la
    dependance n'est pas retiree) ;
  - donnees **a cote de l'exe** (`data/`, `output/`, `templates/`, `config.ini`)
    via `crm/db.app_dir()` ;
  - **backup pre-migration** (`backup.backup_db`) PUIS `db.connect` (migrations +
    garde anti-downgrade `SchemaTooNewError`) au demarrage ;
  - idempotence par nom de fichier (`crm/generator.build_filename`) ;
  - secrets `config.ini` (cles Mailjet) **jamais** exposes : ce module ne lit meme
    pas la configuration — aucune cle ne peut donc transiter vers le frontend.

Transport (cf. design D3) : HTTP sur **127.0.0.1**, **port ephemere** choisi au
demarrage, **jeton de session** exige sur toutes les routes `/api/*`. Le port et le
jeton sont transmis a la coquille (Tauri) via une ligne de handshake sur stdout
(`CRM_SERVER_READY {json}`), lue au lancement.

Lancement direct (dev) :
    python crm_server.py --port 0           # port ephemere, jeton auto
    python crm_server.py --port 8765 --token dev   # fixe (pratique pour Vite)

NB : utiliser `python crm_server.py`, PAS `python -m crm.server` — ce dernier execute
le module comme `__main__`, et les routeurs (`from crm import server as core`) le
re-importent alors sous le nom `crm.server`, ce qui relance `register_all` en plein
import et casse sur un import circulaire.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import logging.handlers
import os
import secrets
import socket
import sys
import threading
import traceback
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import asynccontextmanager
from typing import Any, Callable, Optional

import tempfile
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import (
    backup,
    import_actes,
    import_categories,
    print_settings,
    printing,
    repo,
    templates,
    version,
)
from .db import (
    DocumentsDirError,
    SchemaTooNewError,
    connect,
    documents_dir,
    set_documents_dir,
)

# Ligne de handshake imprimee sur stdout au demarrage : la coquille Tauri y lit le
# port effectif et le jeton de session (cf. design D5 / Open Questions).
HANDSHAKE_PREFIX = "CRM_SERVER_READY "

# Cle `meta` de l'imprimante cible (identique a crm/app.py : base partagee).
PRINTER_KEY = "printer_name"
DOCUMENTS_DIR_KEY = "documents_dir"


# =============================================================================
# Erreurs structurees (codes stables -> presentation FR cote frontend)
# =============================================================================


class ApiError(Exception):
    """Erreur metier traduite en reponse JSON `{error: {code, message}}`.

    `code` est un identifiant **stable** que le frontend mappe vers un message
    francais (cf. tache 3.5). `status` est le code HTTP associe.
    """

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


# Codes d'erreur du contrat (cf. tasks 1.6). Le frontend les traduit en FR.
ERR_WORD_UNAVAILABLE = "WORD_UNAVAILABLE"
ERR_PRINTER_NOT_FOUND = "PRINTER_NOT_FOUND"
ERR_PRINT_FAILED = "PRINT_FAILED"
ERR_TEMPLATE_INVALID = "TEMPLATE_INVALID"
ERR_TEMPLATE_EXISTS = "TEMPLATE_EXISTS"
ERR_NOT_FOUND = "NOT_FOUND"
ERR_SCHEMA_TOO_NEW = "SCHEMA_TOO_NEW"
ERR_VALIDATION = "VALIDATION_ERROR"
# Codes SANS traduction FR figee cote frontend (errors.ts) : le message brut du
# backend passe tel quel a l'utilisateur. A reserver aux erreurs « inattendues »
# (diagnostic) ou techniques ou un message generique masquerait la vraie cause.
ERR_INTERNAL = "INTERNAL"
# Absent de `errors.ts` : le message précis (quel dossier) doit s'afficher.
ERR_DOCUMENTS_DIR = "DOCUMENTS_DIR"
ERR_XLSX = "XLSX_FAILED"  # import/export .xlsx (openpyxl absent, fichier illisible/verrouille...)


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


# =============================================================================
# Gestionnaire d'operations longues (jobs in-memory) + canal SSE
# =============================================================================


class JobManager:
    """Suivi en memoire des operations longues, diffusees en SSE.

    Pour le pilote, les operations longues sont le **test d'impression** et (a
    terme) la generation/envoi. Chaque job possede une file d'evenements
    asyncio ; le frontend s'y abonne via `GET /api/events/{job_id}`. La
    persistance dans la table `jobs` (`repo.create_job`/...) reste disponible
    pour les traitements par lot ; un test d'impression ponctuel n'a pas a la
    polluer, on le garde donc en memoire.
    """

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue] = {}
        self._final: dict[str, dict] = {}  # dernier evenement (pour abonnement tardif)
        self._lock = threading.Lock()

    def create(self) -> str:
        job_id = secrets.token_urlsafe(8)
        with self._lock:
            self._queues[job_id] = asyncio.Queue()
        return job_id

    def _publish(self, job_id: str, event: dict) -> None:
        """Depose un evenement (thread-safe vis-a-vis de la boucle asyncio)."""
        q = self._queues.get(job_id)
        if q is None:
            return
        if event.get("type") in ("done", "error"):
            self._final[job_id] = event
        loop = STATE.loop
        if loop is not None:
            loop.call_soon_threadsafe(q.put_nowait, event)
        else:  # pragma: no cover - hors boucle (ne devrait pas arriver)
            q.put_nowait(event)

    def progress(self, job_id: str, value: float, message: str = "") -> None:
        self._publish(job_id, {"type": "progress", "value": value, "message": message})

    def done(self, job_id: str, result: Any = None) -> None:
        self._publish(job_id, {"type": "done", "result": result})

    def error(self, job_id: str, code: str, message: str) -> None:
        self._publish(job_id, {"type": "error", "code": code, "message": message})

    async def stream(self, job_id: str):
        """Generateur SSE : yield les evenements d'un job jusqu'a done/error."""
        q = self._queues.get(job_id)
        if q is None:
            # Job inconnu (ou deja purge) : on renvoie l'eventuel etat final connu.
            final = self._final.get(job_id)
            if final is not None:
                yield _sse(final)
            else:
                yield _sse(
                    {
                        "type": "error",
                        "code": ERR_NOT_FOUND,
                        "message": "Tâche inconnue.",
                    }
                )
            return
        try:
            while True:
                event = await q.get()
                yield _sse(event)
                if event.get("type") in ("done", "error"):
                    break
        finally:
            with self._lock:
                self._queues.pop(job_id, None)


def _sse(event: dict) -> str:
    """Formate un evenement au format Server-Sent Events."""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


# =============================================================================
# Etat applicatif partage (connexion SQLite unique + verrou)
# =============================================================================


class AppState:
    """Connexion SQLite unique partagee, protegee par un verrou.

    Calque le modele de `crm/app.py` (une connexion `check_same_thread=False`,
    acces serialise). Les handlers FastAPI synchrones s'executent dans un
    threadpool : le verrou garantit qu'un seul acces base a lieu a la fois, ce
    qui evite tout conflit d'ecriture concurrent sur SQLite.
    """

    def __init__(self) -> None:
        self.conn = None  # type: ignore[assignment]
        self.db_lock = threading.Lock()
        self.token: str = ""
        # Operations longues serialisees dans un unique thread worker (COM initialise
        # dans ce thread, jamais dans la boucle ASGI — cf. design R4).
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="crm-job")
        # Operations non terminees, y compris si l'ecran qui les suivait est ferme
        # (la file SSE de JobManager, elle, disparait a la deconnexion du client).
        self.active_jobs: set[Future] = set()
        self.jobs = JobManager()
        self.loop: Optional[asyncio.AbstractEventLoop] = None


STATE = AppState()


def get_conn():
    """Connexion SQLite partagee (levee si le backend n'est pas initialise)."""
    if STATE.conn is None:
        raise ApiError("NOT_READY", "Base de donnees non initialisee.", status=503)
    return STATE.conn


class _Db:
    """Context manager : prend le verrou base pour la duree d'un bloc d'acces."""

    def __enter__(self):
        STATE.db_lock.acquire()
        return get_conn()

    def __exit__(self, *exc):
        STATE.db_lock.release()
        return False


def db() -> _Db:
    return _Db()


# =============================================================================
# Operations longues : execution dans le worker serialise
# =============================================================================


def _run_job(job_id: str, fn: Callable[[Callable[[float, str], None]], Any]) -> None:
    """Execute `fn` dans le thread worker (COM initialise), publie le resultat.

    `fn` recoit un callback `report(value, message)` pour la progression.
    """
    # Initialisation COM dans le thread worker (necessaire pour Word ; inoffensif
    # pour l'impression GDI). Ne jamais initialiser COM dans la boucle ASGI (R4).
    com_ready = False
    if os.name == "nt":
        try:
            import pythoncom  # type: ignore

            pythoncom.CoInitialize()
            com_ready = True
        except Exception:  # noqa: BLE001
            com_ready = False
    try:

        def report(value: float, message: str = "") -> None:
            STATE.jobs.progress(job_id, value, message)

        result = fn(report)
        STATE.jobs.done(job_id, result)
    except ApiError as exc:
        STATE.jobs.error(job_id, exc.code, exc.message)
    except DocumentsDirError as exc:
        STATE.jobs.error(job_id, ERR_DOCUMENTS_DIR, str(exc))
    except Exception as exc:  # noqa: BLE001
        STATE.jobs.error(job_id, ERR_PRINT_FAILED, str(exc))
    finally:
        if com_ready:
            try:
                import pythoncom  # type: ignore

                pythoncom.CoUninitialize()
            except Exception:  # noqa: BLE001
                pass


def submit_job(fn: Callable[[Callable[[float, str], None]], Any]) -> str:
    """Cree un job, le planifie dans le worker serialise, renvoie son identifiant."""
    job_id = STATE.jobs.create()
    future = STATE.executor.submit(_run_job, job_id, fn)
    STATE.active_jobs.add(future)
    future.add_done_callback(STATE.active_jobs.discard)
    return job_id


# =============================================================================
# Modeles (Pydantic) — contrat OpenAPI consomme par le client TypeScript
# =============================================================================


class TemplateOut(BaseModel):
    name: str
    label: str
    categorie: Optional[str] = None
    is_multiligne: bool = False
    document_tags: list[str] = Field(default_factory=list)
    line_tags: list[str] = Field(default_factory=list)


class TemplateCreateIn(BaseModel):
    name: str


class TemplateRenameIn(BaseModel):
    new_name: str


class TemplateCategoryIn(BaseModel):
    categorie: Optional[str] = None


class PlaceholdersOut(BaseModel):
    document_tags: list[str]
    line_tags: list[str]
    auto_tags: list[str]  # remplies depuis le patient (NOM, PRENOM, ...)
    custom_tags: list[str]  # a configurer / saisir


class FieldIn(BaseModel):
    tag: str
    label: str = ""
    type: str = "text"
    default_value: str = ""


class FieldOut(FieldIn):
    pass


class CategoryOut(BaseModel):
    nom: str
    couleur: Optional[str] = None
    icone: Optional[str] = None
    sort_order: int = 0
    whatsapp_message: Optional[str] = None


class CategoryUpsertIn(BaseModel):
    couleur: Optional[str] = None
    icone: Optional[str] = None
    sort_order: int = 0
    whatsapp_message: Optional[str] = None


class CategoryRenameIn(BaseModel):
    ancien: str
    nouveau: str
    reclasser_documents: bool = False


class MailTemplateIn(BaseModel):
    name: str
    mailjet_template_id: int
    is_default: bool = False


class MailTemplateOut(MailTemplateIn):
    id: int


class PrintersOut(BaseModel):
    printers: list[str]
    default: Optional[str] = None
    selected: Optional[str] = None


class DocumentsDirIn(BaseModel):
    path: str = ""  # vide = dossier de l'application


class DocumentsDirOut(BaseModel):
    path: str
    is_custom: bool
    available: bool
    template_count: int


class PrinterSelectIn(BaseModel):
    printer_name: str


class PrinterTestIn(BaseModel):
    printer_name: str
    paper: Optional[str] = None
    color: Optional[str] = None


class PrintConfigIn(BaseModel):
    paper: Optional[str] = None
    color: Optional[str] = None


class PrintConfigOut(PrintConfigIn):
    pass


class PrintTypesOut(BaseModel):
    types: list[str]
    settings: dict[str, Any]


class CategoryValueOut(BaseModel):
    categorie: Optional[str] = None


class ActeIn(BaseModel):
    libelle: str
    prix: float = 0.0
    code: Optional[str] = None
    categorie: Optional[str] = None
    sort_order: int = 0


class ActeOut(ActeIn):
    id: int
    actif: bool = True


class ActeListOut(BaseModel):
    items: list[ActeOut]
    total: int


class ActeCategoriesOut(BaseModel):
    items: list[str]


class ActeActiveIn(BaseModel):
    actif: bool


class ActeImportOut(BaseModel):
    """Compte-rendu d'un import .xlsx du referentiel d'actes."""

    created: int
    updated: int
    skipped: int
    errors: list[str]


class ActeExportIn(BaseModel):
    include_inactive: bool = False


class ActeExportOut(BaseModel):
    """Resultat d'un export : chemin du .xlsx ecrit sur le poste + nombre d'actes."""

    path: str
    count: int


class CategoryImportOut(BaseModel):
    """Compte-rendu d'un import .xlsx de la configuration des catégories."""

    created: int
    updated: int
    skipped: int
    errors: list[str]


class CategoryExportOut(BaseModel):
    """Résultat d'un export : chemin du .xlsx écrit sur le poste + nombre de catégories."""

    path: str
    count: int


class FeaturesSettingsOut(BaseModel):
    whatsapp_api_enabled: bool
    emailing_enabled: bool
    commandes_empreintes_enabled: bool = False


class FeaturesSettingsIn(BaseModel):
    whatsapp_api_enabled: bool
    emailing_enabled: bool
    commandes_empreintes_enabled: bool = False


class WhatsAppSettingsOut(BaseModel):
    whatsapp_phone_number_id: str
    whatsapp_template_name: str
    default_country: str
    has_token: bool
    fallback_message: str


class WhatsAppSettingsIn(BaseModel):
    whatsapp_phone_number_id: str
    whatsapp_access_token: str
    whatsapp_template_name: str
    default_country: str


class JobAcceptedOut(BaseModel):
    job_id: str


class OkOut(BaseModel):
    ok: bool = True


class HealthOut(BaseModel):
    status: str
    version: str
    build: str
    schema_version: int
    busy: bool  # generation, impression ou envoi en cours


# =============================================================================
# Application FastAPI
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    # La boucle asyncio sert au pont thread worker -> SSE.
    STATE.loop = asyncio.get_running_loop()
    # Mode reload (dev) : le worker recharge importe `app` SANS passer par run() — on
    # initialise donc ici si besoin (jeton via env CRM_TOKEN, base SQLite). Sur le
    # chemin normal/prod (run()), STATE.token et STATE.conn sont deja poses avant que
    # le serveur demarre : ces deux gardes sont alors de simples no-op.
    if not STATE.token:
        STATE.token = os.environ.get("CRM_TOKEN", "")
    if STATE.conn is None:
        _init_db()
    yield
    STATE.executor.shutdown(wait=False)


app = FastAPI(
    title="Cabinet CRM — façade de services",
    version=version.__version__,
    description=(
        "Façade HTTP localhost réutilisant le moteur Python du CRM. "
        "Toutes les routes /api/* exigent l'en-tête Authorization: Bearer <jeton>."
    ),
    lifespan=lifespan,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """Rejette toute requete `/api/*` sans le jeton de session attendu.

    Laisse passer : preflight CORS (OPTIONS), `/openapi.json`, `/docs`, `/redoc`
    (confort de dev sur loopback). Le contrat metier vit sous `/api`.
    """
    path = request.url.path
    if request.method == "OPTIONS" or not path.startswith("/api"):
        return await call_next(request)
    auth = request.headers.get("authorization", "")
    expected = f"Bearer {STATE.token}"
    if not STATE.token or auth != expected:
        return JSONResponse(
            status_code=401,
            content={
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Jeton de session manquant ou invalide.",
                }
            },
        )
    return await call_next(request)


# CORS enregistre APRES auth_middleware : l'ordre est PORTEUR. Starlette execute le
# DERNIER middleware ajoute en PREMIER (le plus externe). En placant CORS en dernier,
# il enveloppe AUSSI les reponses d'erreur d'auth (401) : sinon un 401 ressort SANS
# en-tete Access-Control-Allow-Origin et la WebView Tauri (origine tauri.localhost ->
# 127.0.0.1) le voit comme un opaque « Failed to fetch » au lieu du vrai message.
# Loopback + jeton : CORS permissif sans credentials (Authorization, pas de cookie).
# Permet a Vite (dev) et a la WebView Tauri d'appeler le backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ApiError)
async def _api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(DocumentsDirError)
async def _documents_dir_handler(request: Request, exc: DocumentsDirError):
    return await _api_error_handler(request, _err_from_engine(exc))


_log = logging.getLogger("crm.server")


@app.exception_handler(Exception)
async def _unhandled_handler(request: Request, exc: Exception):
    """Filet pour TOUTE exception non geree : sans lui, Starlette renvoie une 500
    brute `{detail: ...}` (sans `error.code`), que le frontend affiche « Une erreur
    est survenue » — opaque, surtout que le sidecar tourne sans console (Tauri).

    On journalise la trace complete (cf. `_setup_file_logging`) et on renvoie la
    structure d'erreur attendue avec le **vrai** message (code `INTERNAL`, non
    traduit cote frontend -> le message brut s'affiche)."""
    _log.error(
        "Erreur non geree sur %s %s :\n%s",
        request.method,
        request.url.path,
        "".join(traceback.format_exception(exc)),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": ERR_INTERNAL,
                "message": f"Erreur interne : {type(exc).__name__}: {exc}",
            }
        },
    )


def _setup_file_logging() -> None:
    """Journalise dans un fichier (best-effort) a cote de la base, pour diagnostiquer
    un sidecar gele sans console (Tauri). Ne bloque jamais le demarrage."""
    try:
        from .db import default_db_path

        log_dir = default_db_path().parent / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            log_dir / "server.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        root.addHandler(handler)
        _log.info("Demarrage du backend (version %s).", version.__version__)
    except Exception:  # noqa: BLE001 -- la journalisation ne doit jamais empecher le run
        pass


def _err_from_engine(exc: Exception) -> ApiError:
    """Traduit une exception du moteur en `ApiError` a code stable."""
    if isinstance(exc, SchemaTooNewError):
        return ApiError(ERR_SCHEMA_TOO_NEW, str(exc), status=409)
    if isinstance(exc, DocumentsDirError):
        return ApiError(ERR_DOCUMENTS_DIR, str(exc), status=503)
    if isinstance(exc, FileExistsError):
        return ApiError(ERR_TEMPLATE_EXISTS, str(exc), status=409)
    if isinstance(exc, FileNotFoundError):
        return ApiError(ERR_NOT_FOUND, str(exc), status=404)
    if isinstance(exc, ValueError):
        return ApiError(ERR_VALIDATION, str(exc), status=400)
    return ApiError(ERR_VALIDATION, str(exc), status=400)


# --- Health -------------------------------------------------------------------


@app.get("/api/health", response_model=HealthOut, tags=["health"])
def health() -> HealthOut:
    from .db import SCHEMA_VERSION

    return HealthOut(
        status="ok",
        version=version.__version__,
        build=version.build_tag(),
        schema_version=SCHEMA_VERSION,
        busy=bool(STATE.active_jobs),
    )


# --- templates.* --------------------------------------------------------------


def _template_to_out(conn, t: templates.Template) -> TemplateOut:
    from src.doc_filler import classify_placeholders

    try:
        doc_tags, line_tags = classify_placeholders(t.path)
    except Exception:  # noqa: BLE001 -- .docx illisible : on n'empeche pas la liste
        doc_tags, line_tags = [], []
    return TemplateOut(
        name=t.name,
        label=t.label,
        categorie=repo.get_template_category(conn, t.name),
        is_multiligne=bool(line_tags),
        document_tags=doc_tags,
        line_tags=line_tags,
    )


@app.get("/api/templates", response_model=list[TemplateOut], tags=["templates"])
def templates_list() -> list[TemplateOut]:
    with db() as conn:
        return [_template_to_out(conn, t) for t in templates.list_templates()]


@app.post("/api/templates", response_model=TemplateOut, tags=["templates"])
def templates_create(body: TemplateCreateIn) -> TemplateOut:
    try:
        t = templates.create_template(body.name)
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    with db() as conn:
        return _template_to_out(conn, t)


@app.post(
    "/api/templates/{name}/rename", response_model=TemplateOut, tags=["templates"]
)
def templates_rename(name: str, body: TemplateRenameIn) -> TemplateOut:
    t = templates.get_template(name)
    if t is None:
        raise ApiError(ERR_NOT_FOUND, f"Modèle introuvable : {name}", status=404)
    try:
        renamed = templates.rename_template(t, body.new_name)
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    with db() as conn:
        repo.rename_template_meta(conn, name, renamed.name)
        return _template_to_out(conn, renamed)


@app.delete("/api/templates/{name}", response_model=OkOut, tags=["templates"])
def templates_delete(name: str) -> OkOut:
    t = templates.get_template(name)
    if t is None:
        raise ApiError(ERR_NOT_FOUND, f"Modèle introuvable : {name}", status=404)
    templates.delete_template(t)
    with db() as conn:
        # Dissocie la categorie du modele supprime (sinon ligne orpheline).
        repo.set_template_category(conn, name, None)
    return OkOut()


@app.post(
    "/api/templates/{name}/open-in-word", response_model=OkOut, tags=["templates"]
)
def templates_open_in_word(name: str) -> OkOut:
    t = templates.get_template(name)
    if t is None:
        raise ApiError(ERR_NOT_FOUND, f"Modèle introuvable : {name}", status=404)
    try:
        templates.open_in_word(t)
    except Exception as exc:  # noqa: BLE001
        raise ApiError(
            ERR_WORD_UNAVAILABLE,
            f"Impossible d'ouvrir le modèle dans Word : {exc}",
            status=500,
        )
    return OkOut()


@app.get(
    "/api/templates/{name}/placeholders",
    response_model=PlaceholdersOut,
    tags=["templates"],
)
def templates_placeholders(name: str) -> PlaceholdersOut:
    from src.doc_filler import classify_placeholders
    from .generator import AUTO_PATIENT_TAGS, DERIVED_NOTE_TAGS

    t = templates.get_template(name)
    if t is None:
        raise ApiError(ERR_NOT_FOUND, f"Modèle introuvable : {name}", status=404)
    try:
        doc_tags, line_tags = classify_placeholders(t.path)
    except Exception as exc:  # noqa: BLE001
        raise ApiError(ERR_TEMPLATE_INVALID, f"Modèle illisible : {exc}", status=400)
    # Auto = remplies sans saisie : balises patient + balises de note derivees
    # (NB_DENTS, ODONTOGRAMME). <DENTS> reste une balise saisie (selecteur FDI).
    auto_set = AUTO_PATIENT_TAGS | DERIVED_NOTE_TAGS
    auto = [tag for tag in doc_tags if tag in auto_set]
    custom = [tag for tag in doc_tags if tag not in auto_set]
    return PlaceholdersOut(
        document_tags=doc_tags, line_tags=line_tags, auto_tags=auto, custom_tags=custom
    )


@app.get(
    "/api/templates/{name}/fields", response_model=list[FieldOut], tags=["templates"]
)
def templates_fields(name: str) -> list[FieldOut]:
    with db() as conn:
        return [
            FieldOut(
                tag=f.tag, label=f.label, type=f.type, default_value=f.default_value
            )
            for f in repo.list_template_fields(conn, name)
        ]


@app.put(
    "/api/templates/{name}/fields", response_model=list[FieldOut], tags=["templates"]
)
def templates_set_fields(name: str, body: list[FieldIn]) -> list[FieldOut]:
    fields = [
        repo.TemplateField(
            template_name=name,
            tag=f.tag,
            label=f.label,
            type=f.type,
            default_value=f.default_value,
        )
        for f in body
    ]
    with db() as conn:
        repo.replace_template_fields(conn, name, fields)
        return [
            FieldOut(
                tag=f.tag, label=f.label, type=f.type, default_value=f.default_value
            )
            for f in repo.list_template_fields(conn, name)
        ]


@app.get(
    "/api/templates/{name}/category",
    response_model=CategoryValueOut,
    tags=["templates"],
)
def templates_get_category(name: str) -> CategoryValueOut:
    with db() as conn:
        return CategoryValueOut(categorie=repo.get_template_category(conn, name))


@app.put("/api/templates/{name}/category", response_model=OkOut, tags=["templates"])
def templates_set_category(name: str, body: TemplateCategoryIn) -> OkOut:
    with db() as conn:
        repo.set_template_category(conn, name, body.categorie)
    return OkOut()


# --- categories.* -------------------------------------------------------------


@app.get("/api/categories", response_model=list[CategoryOut], tags=["categories"])
def categories_list() -> list[CategoryOut]:
    with db() as conn:
        return [
            CategoryOut(
                nom=c.nom,
                couleur=c.couleur,
                icone=c.icone,
                sort_order=c.sort_order,
                whatsapp_message=c.whatsapp_message,
            )
            for c in repo.list_categories(conn)
        ]


@app.put("/api/categories/{nom}", response_model=CategoryOut, tags=["categories"])
def categories_upsert(nom: str, body: CategoryUpsertIn) -> CategoryOut:
    try:
        with db() as conn:
            c = repo.upsert_category(
                conn,
                repo.Category(
                    nom=nom,
                    couleur=body.couleur,
                    icone=body.icone,
                    sort_order=body.sort_order,
                    whatsapp_message=body.whatsapp_message,
                ),
            )
        return CategoryOut(
            nom=c.nom,
            couleur=c.couleur,
            icone=c.icone,
            sort_order=c.sort_order,
            whatsapp_message=c.whatsapp_message,
        )
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)


@app.post("/api/categories/rename", response_model=OkOut, tags=["categories"])
def categories_rename(body: CategoryRenameIn) -> OkOut:
    from . import generator

    try:
        with db() as conn:
            reclasses = repo.rename_category(
                conn,
                body.ancien,
                body.nouveau,
                reclasser_documents=body.reclasser_documents,
            )
            if body.reclasser_documents and reclasses:
                # Deplacement des fichiers HORS transaction (cf. repo.rename_category).
                generator.move_documents_to_category(conn, reclasses, body.nouveau)
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    return OkOut()


@app.get(
    "/api/categories/export", response_model=CategoryExportOut, tags=["categories"]
)
def categories_export() -> CategoryExportOut:
    """Exporte la configuration des catégories en .xlsx sur le poste, puis ouvre le fichier."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = documents_dir() / "exports" / f"categories_{stamp}.xlsx"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with db() as conn:
            count = import_categories.export_categories(path, conn=conn)
    except RuntimeError as exc:
        raise ApiError(ERR_XLSX, str(exc), status=400)
    except OSError as exc:
        raise ApiError(
            ERR_XLSX, f"Impossible d'écrire le fichier d'export : {exc}", status=400
        )
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:  # pragma: no cover
            import subprocess

            subprocess.Popen(["xdg-open", str(path)])
    except Exception:  # noqa: BLE001
        pass
    return CategoryExportOut(path=str(path), count=count)


@app.post(
    "/api/categories/import", response_model=CategoryImportOut, tags=["categories"]
)
async def categories_import(
    file: UploadFile = File(...), dry_run: bool = False
) -> CategoryImportOut:
    """Importe un .xlsx des catégories (Nom, Couleur, Icone, Ordre, Message WhatsApp)."""
    data = await file.read()
    name = file.filename or "categories.xlsx"
    tmp = Path(tempfile.gettempdir()) / f"crm_categories_import_{name}"
    if tmp.suffix.lower() != ".xlsx":
        tmp = tmp.with_suffix(".xlsx")
    try:
        tmp.write_bytes(data)
        if not dry_run:
            backup.backup_db()
        with db() as conn:
            summary = import_categories.import_categories(
                tmp, dry_run=dry_run, conn=conn
            )
        return CategoryImportOut(
            created=summary.created,
            updated=summary.updated,
            skipped=summary.skipped,
            errors=summary.errors,
        )
    except RuntimeError as exc:
        raise ApiError(ERR_XLSX, str(exc), status=400)
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


# --- mailTemplates.* ----------------------------------------------------------


@app.get(
    "/api/mail-templates", response_model=list[MailTemplateOut], tags=["mailTemplates"]
)
def mail_templates_list() -> list[MailTemplateOut]:
    with db() as conn:
        return [
            MailTemplateOut(
                id=m.id,
                name=m.name,
                mailjet_template_id=m.mailjet_template_id,
                is_default=m.is_default,
            )
            for m in repo.list_mail_templates(conn)
        ]


@app.post("/api/mail-templates", response_model=MailTemplateOut, tags=["mailTemplates"])
def mail_templates_create(body: MailTemplateIn) -> MailTemplateOut:
    with db() as conn:
        m = repo.create_mail_template(
            conn,
            repo.MailTemplate(
                id=None,
                name=body.name,
                mailjet_template_id=body.mailjet_template_id,
                is_default=body.is_default,
            ),
        )
        return MailTemplateOut(
            id=m.id,
            name=m.name,
            mailjet_template_id=m.mailjet_template_id,
            is_default=m.is_default,
        )


@app.put(
    "/api/mail-templates/{tid}", response_model=MailTemplateOut, tags=["mailTemplates"]
)
def mail_templates_update(tid: int, body: MailTemplateIn) -> MailTemplateOut:
    with db() as conn:
        repo.update_mail_template(
            conn,
            repo.MailTemplate(
                id=tid,
                name=body.name,
                mailjet_template_id=body.mailjet_template_id,
                is_default=body.is_default,
            ),
        )
        for m in repo.list_mail_templates(conn):
            if m.id == tid:
                return MailTemplateOut(
                    id=m.id,
                    name=m.name,
                    mailjet_template_id=m.mailjet_template_id,
                    is_default=m.is_default,
                )
    raise ApiError(ERR_NOT_FOUND, f"Modèle d'email introuvable : {tid}", status=404)


@app.delete("/api/mail-templates/{tid}", response_model=OkOut, tags=["mailTemplates"])
def mail_templates_delete(tid: int) -> OkOut:
    with db() as conn:
        repo.delete_mail_template(conn, tid)
    return OkOut()


@app.post(
    "/api/mail-templates/{tid}/default", response_model=OkOut, tags=["mailTemplates"]
)
def mail_templates_set_default(tid: int) -> OkOut:
    with db() as conn:
        repo.set_default_mail_template(conn, tid)
    return OkOut()


# --- printers.* + settings.* (imprimante) -------------------------------------


@app.get("/api/printers", response_model=PrintersOut, tags=["printers"])
def printers_list() -> PrintersOut:
    with db() as conn:
        selected = repo.get_setting(conn, PRINTER_KEY)
    return PrintersOut(
        printers=printing.list_printers(),
        default=printing.default_printer(),
        selected=selected,
    )


@app.post(
    "/api/printers/test",
    response_model=JobAcceptedOut,
    status_code=202,
    tags=["printers"],
)
def printers_test(body: PrinterTestIn) -> JobAcceptedOut:
    """Lance un test d'impression (operation longue) : 202 + job_id, suivi en SSE."""
    name = (body.printer_name or "").strip()
    if not name:
        raise ApiError(ERR_VALIDATION, "Aucune imprimante sélectionnée.", status=400)
    if name not in printing.list_printers():
        raise ApiError(
            ERR_PRINTER_NOT_FOUND, f"Imprimante introuvable : {name}", status=404
        )
    # Valeurs inconnues normalisees a None (= « defaut imprimante ») ; le rendu
    # tolere de toute facon un format/couleur inconnu (repli sur le defaut).
    paper = body.paper if body.paper in print_settings.PAPERS else None
    color = body.color if body.color in print_settings.COLORS else None

    def task(report):
        report(0.1, f"Préparation du test sur {name}…")
        try:
            printing.print_test_page(name, paper=paper, color=color)
        except Exception as exc:  # noqa: BLE001
            raise ApiError(ERR_PRINT_FAILED, f"Échec de l'impression : {exc}")
        report(1.0, "Page de test envoyée.")
        return {"printer": name}

    return JobAcceptedOut(job_id=submit_job(task))


@app.put("/api/settings/printer", response_model=OkOut, tags=["settings"])
def settings_set_printer(body: PrinterSelectIn) -> OkOut:
    with db() as conn:
        repo.set_setting(conn, PRINTER_KEY, body.printer_name)
    return OkOut()


def _documents_dir_out(path: str) -> DocumentsDirOut:
    try:
        root, count = str(documents_dir()), len(templates.list_templates())
    except OSError:
        return DocumentsDirOut(
            path=path, is_custom=True, available=False, template_count=0
        )
    return DocumentsDirOut(
        path=root, is_custom=bool(path), available=True, template_count=count
    )


@app.get(
    "/api/settings/documents-dir", response_model=DocumentsDirOut, tags=["settings"]
)
def settings_get_documents_dir() -> DocumentsDirOut:
    with db() as conn:
        return _documents_dir_out(repo.get_setting(conn, DOCUMENTS_DIR_KEY) or "")


@app.put(
    "/api/settings/documents-dir", response_model=DocumentsDirOut, tags=["settings"]
)
def settings_set_documents_dir(body: DocumentsDirIn) -> DocumentsDirOut:
    """Choisit le dossier qui contient `output/`, `templates/` et `exports/`.

    Aucun fichier n'est déplacé : l'utilisateur désigne un dossier déjà en place."""
    # « Copier en tant que chemin » (Windows) entoure le chemin de guillemets.
    path = body.path.strip().strip('"').strip()
    if path:
        _check_documents_dir(Path(path))
    if STATE.active_jobs:
        raise ApiError(
            ERR_DOCUMENTS_DIR,
            "Une opération est en cours. Réessayez quand elle sera terminée.",
            status=409,
        )
    with db() as conn:
        repo.set_setting(conn, DOCUMENTS_DIR_KEY, path)
        set_documents_dir(path)
        _relink_moved_files(conn)
        backup.copy_latest_to_documents_dir()
        return _documents_dir_out(path)


def _check_documents_dir(root: Path) -> None:
    if not root.is_absolute() or not root.is_dir():
        raise ApiError(ERR_DOCUMENTS_DIR, f"Dossier introuvable : {root}")
    if root.name.lower() in ("output", "templates", "exports"):
        raise ApiError(
            ERR_DOCUMENTS_DIR,
            f"Choisissez le dossier qui contient « {root.name} », pas « {root.name} ».",
        )
    probe = root / ".cabinet-crm-test"
    try:
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as exc:
        raise ApiError(
            ERR_DOCUMENTS_DIR, f"Impossible d'écrire dans ce dossier : {exc}"
        ) from exc


@app.get("/api/settings/print-types", response_model=PrintTypesOut, tags=["settings"])
def settings_print_types() -> PrintTypesOut:
    """Types reglables (noms de modeles + types de documents deja generes)."""
    names = {t.name for t in templates.list_templates()}
    with db() as conn:
        names |= set(repo.all_document_types(conn))
        cfg = print_settings.all_settings(conn)
    return PrintTypesOut(types=sorted(names), settings=cfg)


@app.get(
    "/api/settings/print/{doc_type}", response_model=PrintConfigOut, tags=["settings"]
)
def settings_get_print(doc_type: str) -> PrintConfigOut:
    with db() as conn:
        cfg = print_settings.get_settings_for(conn, doc_type)
    return PrintConfigOut(paper=cfg.get("paper"), color=cfg.get("color"))


@app.put("/api/settings/print/{doc_type}", response_model=OkOut, tags=["settings"])
def settings_set_print(doc_type: str, body: PrintConfigIn) -> OkOut:
    with db() as conn:
        print_settings.set_settings_for(conn, doc_type, body.paper, body.color)
    return OkOut()


@app.get(
    "/api/settings/features", response_model=FeaturesSettingsOut, tags=["settings"]
)
def settings_get_features() -> FeaturesSettingsOut:
    with db() as conn:
        whatsapp_api_enabled = repo.get_setting(conn, "whatsapp_api_enabled") == "true"
        emailing_enabled = repo.get_setting(conn, "emailing_enabled") != "false"
        commandes_empreintes_enabled = (
            repo.get_setting(conn, "commandes_empreintes_enabled") == "true"
        )
    return FeaturesSettingsOut(
        whatsapp_api_enabled=whatsapp_api_enabled,
        emailing_enabled=emailing_enabled,
        commandes_empreintes_enabled=commandes_empreintes_enabled,
    )


@app.put("/api/settings/features", response_model=OkOut, tags=["settings"])
def settings_set_features(body: FeaturesSettingsIn) -> OkOut:
    with db() as conn:
        repo.set_setting(
            conn,
            "whatsapp_api_enabled",
            "true" if body.whatsapp_api_enabled else "false",
        )
        repo.set_setting(
            conn, "emailing_enabled", "true" if body.emailing_enabled else "false"
        )
        repo.set_setting(
            conn,
            "commandes_empreintes_enabled",
            "true" if body.commandes_empreintes_enabled else "false",
        )
    return OkOut()


@app.get(
    "/api/settings/whatsapp", response_model=WhatsAppSettingsOut, tags=["settings"]
)
def settings_get_whatsapp() -> WhatsAppSettingsOut:
    from src.config import load_config

    with db() as conn:
        phone_id = repo.get_setting(conn, "whatsapp_phone_number_id") or ""
        token = repo.get_setting(conn, "whatsapp_access_token") or ""
        template_name = (
            repo.get_setting(conn, "whatsapp_template_name") or "envoi_document"
        )
        default_country = repo.get_setting(conn, "default_country") or "+216"

    try:
        cfg = load_config()
        fallback_msg = cfg.whatsapp.message_repli
    except Exception:
        fallback_msg = "Bonjour <PRENOM> <NOM>, voici votre <DOCUMENT>."

    return WhatsAppSettingsOut(
        whatsapp_phone_number_id=phone_id,
        whatsapp_template_name=template_name,
        default_country=default_country,
        has_token=bool(token),
        fallback_message=fallback_msg,
    )


@app.put("/api/settings/whatsapp", response_model=OkOut, tags=["settings"])
def settings_set_whatsapp(body: WhatsAppSettingsIn) -> OkOut:
    with db() as conn:
        repo.set_setting(
            conn, "whatsapp_phone_number_id", body.whatsapp_phone_number_id
        )
        repo.set_setting(conn, "whatsapp_template_name", body.whatsapp_template_name)
        repo.set_setting(conn, "default_country", body.default_country)

        token = body.whatsapp_access_token.strip()
        if token and token != "••••••••":
            repo.set_setting(conn, "whatsapp_access_token", token)

    return OkOut()


# --- actes.* ------------------------------------------------------------------


def _acte_out(a: repo.Acte) -> ActeOut:
    return ActeOut(
        id=a.id,
        libelle=a.libelle,
        prix=a.prix,
        code=a.code,
        categorie=a.categorie,
        actif=a.actif,
        sort_order=a.sort_order,
    )


@app.get("/api/actes", response_model=ActeListOut, tags=["actes"])
def actes_list(
    search: str = "",
    include_inactive: bool = False,
    categorie: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
) -> ActeListOut:
    """Liste des actes. `categorie` filtre sur une categorie exacte ; la valeur
    sentinelle « (sans) » ne retient que les actes sans categorie."""
    with db() as conn:
        actes = repo.list_actes(
            conn,
            search=search,
            actifs_seulement=not include_inactive,
            categorie=categorie,
            limit=limit,
            offset=offset,
        )
        total = repo.count_actes(
            conn,
            search=search,
            actifs_seulement=not include_inactive,
            categorie=categorie,
        )
    return ActeListOut(items=[_acte_out(a) for a in actes], total=total)


@app.get("/api/actes/categories", response_model=ActeCategoriesOut, tags=["actes"])
def actes_categories(include_inactive: bool = False) -> ActeCategoriesOut:
    """Categories distinctes presentes dans le referentiel (filtre + suggestions)."""
    with db() as conn:
        cats = repo.list_acte_categories(conn, actifs_seulement=not include_inactive)
    return ActeCategoriesOut(items=cats)


@app.post("/api/actes", response_model=ActeOut, tags=["actes"])
def actes_create(body: ActeIn) -> ActeOut:
    try:
        with db() as conn:
            a = repo.create_acte(
                conn,
                repo.Acte(
                    id=None,
                    libelle=body.libelle,
                    prix=body.prix,
                    code=body.code,
                    categorie=body.categorie,
                    sort_order=body.sort_order,
                ),
            )
        return _acte_out(a)
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)


@app.put("/api/actes/{acte_id}", response_model=ActeOut, tags=["actes"])
def actes_update(acte_id: int, body: ActeIn) -> ActeOut:
    try:
        with db() as conn:
            existing = repo.get_acte(conn, acte_id)
            if existing is None:
                raise ApiError(
                    ERR_NOT_FOUND, f"Acte introuvable : {acte_id}", status=404
                )
            repo.update_acte(
                conn,
                repo.Acte(
                    id=acte_id,
                    libelle=body.libelle,
                    prix=body.prix,
                    code=body.code,
                    categorie=body.categorie,
                    actif=existing.actif,
                    sort_order=body.sort_order,
                ),
            )
            a = repo.get_acte(conn, acte_id)
        return _acte_out(a)
    except ApiError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)


@app.post("/api/actes/{acte_id}/active", response_model=OkOut, tags=["actes"])
def actes_set_active(acte_id: int, body: ActeActiveIn) -> OkOut:
    with db() as conn:
        repo.set_acte_actif(conn, acte_id, body.actif)
    return OkOut()


@app.post("/api/actes/export", response_model=ActeExportOut, tags=["actes"])
def actes_export(body: ActeExportIn) -> ActeExportOut:
    """Exporte le referentiel d'actes en .xlsx sur le poste, puis ouvre le fichier
    avec l'application par defaut (Excel).

    Modele « cote serveur » comme l'ouverture des documents/factures (`os.startfile`) :
    le sidecar tourne sur la machine de l'utilisateur. On evite ainsi la limite de la
    WebView Tauri, qui ne declenche pas le telechargement d'un blob `<a download>`
    (qui ne marche qu'en navigateur, d'ou « ok en dev web, KO dans l'exe »).

    Le classeur porte une colonne ID (cle de rapprochement au reimport) : on edite des
    lignes / on en ajoute, puis on reimporte via POST /api/actes/import.
    `include_inactive` ajoute les actes desactives.
    """
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = documents_dir() / "exports" / f"referentiel_actes_{stamp}.xlsx"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with db() as conn:
            count = import_actes.export_actes(
                path, include_inactive=body.include_inactive, conn=conn
            )
    except RuntimeError as exc:  # openpyxl absent dans le build, etc. : message clair
        raise ApiError(ERR_XLSX, str(exc), status=400)
    except (
        OSError
    ) as exc:  # dossier non inscriptible, fichier verrouille (ouvert dans Excel)
        raise ApiError(
            ERR_XLSX, f"Impossible d'ecrire le fichier d'export : {exc}", status=400
        )
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    try:  # ouverture best-effort : le fichier est ecrit meme si Excel ne s'ouvre pas
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:  # pragma: no cover
            import subprocess

            subprocess.Popen(["xdg-open", str(path)])
    except Exception:  # noqa: BLE001
        pass
    return ActeExportOut(path=str(path), count=count)


@app.post("/api/actes/import", response_model=ActeImportOut, tags=["actes"])
async def actes_import(
    file: UploadFile = File(...), dry_run: bool = False
) -> ActeImportOut:
    """Importe un .xlsx du referentiel (cle de rapprochement : ID -> code -> libelle).

    Met a jour les actes existants, cree les nouvelles lignes. Une sauvegarde de la
    base est prise avant ecriture (sauf en simulation `dry_run`).
    """
    data = await file.read()
    name = file.filename or "actes.xlsx"
    tmp = Path(tempfile.gettempdir()) / f"crm_actes_import_{name}"
    if tmp.suffix.lower() != ".xlsx":
        tmp = tmp.with_suffix(".xlsx")
    try:
        tmp.write_bytes(data)
        if not dry_run:
            backup.backup_db()  # filet de securite avant un import en masse
        with db() as conn:
            summary = import_actes.import_actes(tmp, dry_run=dry_run, conn=conn)
        return ActeImportOut(
            created=summary.created,
            updated=summary.updated,
            skipped=summary.skipped,
            errors=summary.errors,
        )
    except RuntimeError as exc:  # openpyxl absent / feuille introuvable
        raise ApiError(ERR_XLSX, str(exc), status=400)
    except Exception as exc:  # noqa: BLE001
        raise _err_from_engine(exc)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


# --- Operations longues : canal SSE -------------------------------------------


@app.get("/api/events/{job_id}", tags=["jobs"])
async def events(job_id: str):
    """Flux Server-Sent Events de progression/achevement d'une operation longue."""
    return StreamingResponse(
        STATE.jobs.stream(job_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# --- settings/rappels.* -------------------------------------------------------
# Paramètres Rappels (meta) + état de la tâche planifiée Windows.
# Clés meta utilisées :
#   rappels_notifs_enabled       : "true" (défaut) | "false"
#   rappels_scheduler_interval   : entier en minutes (défaut 15)
#   rappels_default_country      : indicatif pays ex. "+216" (défaut)


class RappelsSettingsOut(BaseModel):
    notifs_enabled: bool
    scheduler_interval: int
    default_country: str
    task_present: bool
    task_enabled: bool
    task_status: Optional[str] = None
    task_last_run: Optional[str] = None
    task_next_run: Optional[str] = None


class RappelsSettingsIn(BaseModel):
    notifs_enabled: bool
    scheduler_interval: int
    default_country: str


@app.get("/api/settings/rappels", response_model=RappelsSettingsOut, tags=["settings"])
def settings_get_rappels() -> RappelsSettingsOut:
    """Lit les paramètres Rappels et l'état courant du worker tray de fond.

    Les champs `task_*` reflètent désormais l'inscription au démarrage
    (HKCU\\...\\Run) du worker tray `crm-tray.exe`, et non plus l'ancienne
    tâche planifiée `schtasks`. Conservés pour compatibilité du frontend.
    """
    from . import autostart

    with db() as conn:
        notifs_enabled = repo.get_setting(conn, "rappels_notifs_enabled") != "false"
        interval_raw = repo.get_setting(conn, "rappels_scheduler_interval")
        try:
            interval = int(interval_raw or "15")
        except (TypeError, ValueError):
            interval = 15
        default_country = repo.get_setting(conn, "rappels_default_country") or "+216"

    present = autostart.is_installed()
    return RappelsSettingsOut(
        notifs_enabled=notifs_enabled,
        scheduler_interval=interval,
        default_country=default_country,
        task_present=present,
        task_enabled=present,  # inscrit au Run = actif au prochain logon
        task_status="worker tray (HKCU Run)" if present else None,
        task_last_run=None,
        task_next_run=None,
    )


@app.put("/api/settings/rappels", response_model=OkOut, tags=["settings"])
def settings_set_rappels(body: RappelsSettingsIn) -> OkOut:
    """Met à jour les paramètres Rappels.

    L'intervalle est relu par le worker tray à chaque cycle (meta
    `rappels_scheduler_interval`) — pas besoin de réinstaller quoi que ce soit.
    """
    if body.scheduler_interval < 1:
        raise ApiError(ERR_VALIDATION, "L'intervalle doit être ≥ 1 minute.", status=400)
    if not body.default_country.strip():
        raise ApiError(
            ERR_VALIDATION, "L'indicatif pays ne peut pas être vide.", status=400
        )

    with db() as conn:
        repo.set_setting(
            conn, "rappels_notifs_enabled", "true" if body.notifs_enabled else "false"
        )
        repo.set_setting(
            conn, "rappels_scheduler_interval", str(body.scheduler_interval)
        )
        repo.set_setting(conn, "rappels_default_country", body.default_country.strip())

    # L'intervalle est relu à chaque cycle par le worker tray : aucun
    # réenregistrement nécessaire. On s'assure juste que l'autostart est en place.
    try:
        from . import autostart

        autostart.install()
    except Exception:  # noqa: BLE001 — best-effort, ne bloque pas la sauvegarde
        pass

    return OkOut()


@app.post(
    "/api/settings/rappels/install-task",
    response_model=RappelsSettingsOut,
    tags=["settings"],
)
def settings_install_rappels_task() -> RappelsSettingsOut:
    """Force la (ré)installation de l'autostart du worker tray (HKCU Run).

    Utile si l'entrée a été supprimée manuellement ou si l'exe a été déplacé.
    Nettoie aussi l'ancienne tâche planifiée `schtasks` si elle traîne.
    """
    from . import autostart

    with db() as conn:
        interval_raw = repo.get_setting(conn, "rappels_scheduler_interval")
        try:
            interval = int(interval_raw or "15")
        except (TypeError, ValueError):
            interval = 15
        notifs_enabled = repo.get_setting(conn, "rappels_notifs_enabled") != "false"
        default_country = repo.get_setting(conn, "rappels_default_country") or "+216"

    autostart.install()
    present = autostart.is_installed()
    return RappelsSettingsOut(
        notifs_enabled=notifs_enabled,
        scheduler_interval=interval,
        default_country=default_country,
        task_present=present,
        task_enabled=present,
        task_status="worker tray (HKCU Run)" if present else None,
        task_last_run=None,
        task_next_run=None,
    )


@app.post(
    "/api/settings/rappels/test-notification", response_model=OkOut, tags=["settings"]
)
def settings_test_rappels_notification() -> OkOut:
    """Émet une notification test Windows 11.

    Journalise le diagnostic (OS, disponibilité PowerShell/pywin32/plyer, moteur
    utilisé) via le logger `crm.service` — qui écrit déjà dans `logs/service.log`
    (RotatingFileHandler), évitant un fichier ad hoc qui grandirait sans limite.
    """
    import shutil
    import sys

    log = logging.getLogger("crm.service")
    log.info("=== TEST NOTIFICATION (endpoint test-notification appelé) ===")
    log.info("OS: %s", sys.platform)
    try:
        ps_path = shutil.which("powershell")
        log.info("powershell.exe: %s", ps_path or "INTROUVABLE")
    except Exception as exc:  # noqa: BLE001
        log.warning("shutil.which(powershell) erreur: %s", exc)

    try:
        from .service import _notify_windows

        # Disponibilité des moteurs de secours (pour diagnostic).
        try:
            import win32api  # noqa: F401
            import win32con  # noqa: F401
            import win32gui  # noqa: F401

            log.info("pywin32 (win32gui, win32con, win32api) importable.")
        except Exception as exc:  # noqa: BLE001
            log.info("pywin32 non importable: %s", exc)
        try:
            from plyer import notification  # noqa: F401

            log.info("plyer importable.")
        except Exception as exc:  # noqa: BLE001
            log.info("plyer non importable: %s", exc)

        moteur = _notify_windows(
            "Test Cabinet CRM", "Les notifications fonctionnent."
        )
        log.info("Moteur utilisé: %s", moteur or "AUCUN (tous échoués)")
    except Exception as exc:  # noqa: BLE001
        log.exception("Erreur inattendue durant le test de notification: %s", exc)
    log.info("=== FIN TEST NOTIFICATION ===")
    return OkOut()


# =============================================================================
# Routeurs de domaine (Patients, fiche, Documents, Finances, Prestataires,
# Travaux, Tableau de bord). Enregistres ICI, en bas du module : toute l'infra
# partagee (db, submit_job, ApiError, _err_from_engine, codes d'erreur, OkOut,
# JobAcceptedOut) est deja definie, donc les routeurs peuvent l'importer sans
# cycle. L'ecran Parametrage (routes ci-dessus) reste inchange.
# =============================================================================

from .routers import register_all  # noqa: E402

register_all(app)


# =============================================================================
# Demarrage du serveur (port ephemere loopback + jeton + handshake stdout)
# =============================================================================


def _relink_moved_files(conn) -> None:
    """Best-effort : ne bloque ni le démarrage ni le choix du dossier."""
    try:
        from . import generator

        generator.relink_moved_files(conn, generator.output_dir())
    except Exception as e:  # noqa: BLE001
        _log.error("Liens vers les fichiers déplacés non réparés : %s", e)


def _init_db() -> None:
    """Backup pre-migration PUIS ouverture (migrations + anti-downgrade).

    Ordre impose par CLAUDE.md : `backup.backup_db()` doit s'executer AVANT
    `connect()` (qui migre la base en place). `connect()` ecrit en plus une copie
    etiquetee pre-migration et refuse une base plus recente (`SchemaTooNewError`).
    """
    try:
        from . import config_migrate
        from .version import _frozen
        from src.config import app_dir
        config_path = app_dir() / "config.ini"
        default_path = (
            app_dir() / "resources" / "config.default.ini"
            if _frozen()
            else app_dir() / "config.default.ini"
        )
        config_migrate.migrate(config_path, default_path)
    except Exception as e:
        _log.error("Erreur lors de la migration de config.ini : %s", e)

    backup.backup_db()
    conn = connect()
    # Un job 'en_cours' ne survit pas a un arret : marquer interrompu au demarrage
    # (coherent avec crm/app.py ; base partagee).
    try:
        repo.mark_stale_jobs_interrupted(conn)
    except Exception:  # noqa: BLE001
        pass
    STATE.conn = conn
    # Avant la réparation des liens : elle viserait sinon le dossier de l'application.
    set_documents_dir(repo.get_setting(conn, DOCUMENTS_DIR_KEY))
    _relink_moved_files(conn)
    backup.copy_latest_to_documents_dir()
    # Filet de sécurité rappels : traite les rappels « planifie » échus dès
    # l'ouverture de l'app, même si la tâche planifiée Windows est absente,
    # désactivée ou n'a pas tourné (PC éteint, exe déplacé, etc.). Spécifié
    # dans `openspec/specs/rappels/spec.md` (« Présentation des rappels dus au
    # démarrage »). Idempotent (seuls les `planifie` sont touchés).
    # NB : aucune notification Windows n'est émise ici — le frontend affiche
    # un toast in-app résumé au démarrage (évite le double-toast).
    try:
        from . import rappels as _rappels_logic

        _rappels_logic.traiter_rappels_dus(conn)
    except Exception:  # noqa: BLE001
        pass
    # Installe/vérifie l'autostart du worker tray (HKCU Run, sans admin) pour le
    # service de fond des rappels. Idempotent : ne réinscrit que si absent.
    # Best-effort : ne bloque jamais le démarrage.
    try:
        from . import autostart as _autostart

        _autostart.install()
    except Exception:  # noqa: BLE001
        pass


def _signaler_echec_demarrage(exc: Exception) -> None:
    """Journalise ET affiche un echec de demarrage : sans handshake, la coquille
    Tauri n'ouvre aucune fenetre et l'utilisateur ne verrait rien."""
    _log.error("Demarrage impossible.", exc_info=exc)
    raison = (
        "La base de données provient d'une version plus récente de l'application. "
        "Installez la dernière version."
        if isinstance(exc, SchemaTooNewError)
        else str(exc) or type(exc).__name__
    )
    if os.name == "nt":
        import ctypes

        # 0x10 = icone d'erreur, 0x10000 = premier plan. Bloque jusqu'au clic sur OK.
        ctypes.windll.user32.MessageBoxW(
            None,
            f"L'application ne peut pas démarrer.\n\n{raison}",
            "Cabinet CRM",
            0x10 | 0x10000,
        )


def create_server(
    host: str, port: int, token: str
) -> tuple[uvicorn.Server, socket.socket, int]:
    """Lie un socket loopback (port ephemere si port=0) et prepare le serveur."""
    STATE.token = token
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    actual_port = sock.getsockname()[1]
    config = uvicorn.Config(app, log_level="warning", access_log=False)
    server = uvicorn.Server(config)
    return server, sock, actual_port


def _set_process_title(title: str) -> None:
    """Donne un nom parlant au process plutot que le generique « python.exe ».

    Windows : `SetConsoleTitleW` renomme la fenetre console — c'est l'intitule que le
    Gestionnaire des taches affiche pour une appli console (onglet « Processus »),
    ce qui distingue ce sidecar des autres `python.exe` en dev. `setproctitle`, s'il
    est installe, ajuste en plus le titre lu par d'autres outils / plateformes. En
    production (exe PyInstaller) l'image s'appelle deja `crm-server.exe`. Best-effort :
    ne leve jamais (le serveur doit demarrer meme si le renommage echoue)."""
    try:
        import setproctitle  # type: ignore

        setproctitle.setproctitle(title)
    except Exception:  # noqa: BLE001
        pass
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleTitleW(title)
        except Exception:  # noqa: BLE001
            pass


def _parent_pids_to_watch() -> list[int]:
    """PID(s) dont la mort doit entrainer l'arret du sidecar.

    On surveille DEUX ancetres car l'exe PyInstaller onefile tourne en **deux
    process** (bootloader -> app) : le parent direct (`getppid`) est le bootloader
    — c'est lui que la coquille Tauri tue a la fermeture normale ; `CRM_PARENT_PID`
    (injecte par la coquille = PID de `cabinet-crm.exe`) couvre, lui, l'arret BRUTAL
    de Tauri (Gestionnaire des taches/crash), ou le bootloader ne meurt pas tout
    seul. Mourir des que l'UN des deux disparait couvre les deux cas. Doublons et
    PID invalides ecartes."""
    pids: list[int] = []
    env_pid = os.environ.get("CRM_PARENT_PID")
    if env_pid:
        try:
            pids.append(int(env_pid))
        except ValueError:
            pass
    ppid = os.getppid()
    if ppid and ppid > 1:
        pids.append(ppid)
    # dedup en preservant l'ordre, et > 1 (PID 1 = deja reparente)
    seen: set[int] = set()
    return [p for p in pids if p > 1 and not (p in seen or seen.add(p))]


def _watch_parent_and_exit() -> None:
    """Termine le sidecar si l'un de ses process parents (coquille Tauri) disparait.

    Filet anti-orphelin : la coquille tue normalement le sidecar a la fermeture
    (`RunEvent::Exit`), mais un arret BRUTAL du parent (kill via le Gestionnaire des
    taches, crash) laisserait ce process actif. Plusieurs sidecars orphelins se
    disputeraient alors le meme `cabinet.db` (verrou SQLite) et feraient echouer le
    demarrage du lancement suivant. On surveille donc les parents (cf.
    `_parent_pids_to_watch`) et on coupe net des que l'un meurt. Best-effort : ne
    leve jamais ; desactivable via CRM_NO_PARENT_WATCH=1."""
    if os.environ.get("CRM_NO_PARENT_WATCH"):
        return
    pids = _parent_pids_to_watch()
    if not pids:
        return  # aucun parent identifiable

    def _runner() -> None:
        try:
            if os.name == "nt":
                import ctypes

                kernel32 = ctypes.windll.kernel32
                kernel32.OpenProcess.restype = ctypes.c_void_p
                kernel32.OpenProcess.argtypes = [
                    ctypes.c_uint32,
                    ctypes.c_int,
                    ctypes.c_uint32,
                ]
                kernel32.WaitForMultipleObjects.argtypes = [
                    ctypes.c_uint32,
                    ctypes.POINTER(ctypes.c_void_p),
                    ctypes.c_int,
                    ctypes.c_uint32,
                ]
                kernel32.WaitForMultipleObjects.restype = ctypes.c_uint32
                SYNCHRONIZE = 0x00100000
                INFINITE = 0xFFFFFFFF
                handles = []
                for p in pids:
                    h = kernel32.OpenProcess(SYNCHRONIZE, False, p)
                    if h:
                        handles.append(h)
                if not handles:
                    return  # parents deja partis / inaccessibles : pas de faux positif
                # Les handles restent valides meme si un PID est reutilise apres coup.
                arr = (ctypes.c_void_p * len(handles))(*handles)
                # bWaitAll=False -> rend la main des qu'UN parent meurt.
                kernel32.WaitForMultipleObjects(len(handles), arr, 0, INFINITE)
            else:  # repli generique (l'app vise Windows, mais restons portables)
                import time

                alive = True
                while alive:
                    for p in pids:
                        try:
                            os.kill(p, 0)  # signal 0 = simple test d'existence
                        except OSError:
                            alive = False
                            break
                    if alive:
                        time.sleep(1.0)
        except Exception:  # noqa: BLE001 - jamais bloquant
            return
        # Un parent a disparu : sortie immediate. L'OS libere socket, verrou SQLite et
        # COM ; SQLite rejoue son journal au prochain demarrage si une ecriture courait.
        os._exit(0)

    threading.Thread(target=_runner, name="crm-parent-watch", daemon=True).start()


def run(
    host: str = "127.0.0.1",
    port: int = 0,
    token: Optional[str] = None,
    reload: bool = False,
) -> None:
    """Demarre le backend : init base, handshake stdout, boucle ASGI (bloquant).

    `reload=True` est reserve au DEV : il delegue a uvicorn la surveillance des
    fichiers Python (`crm/`, `src/`) et le redemarrage a chaud du worker. Le jeton est
    propage au sous-process recharge via l'environnement (`CRM_TOKEN`) et la base est
    initialisee par le `lifespan` cote worker (run() ne pose alors ni socket ni base).
    Un port FIXE est requis (un port ephemere n'est pas rechargeable). Le chemin de
    PROD (exe PyInstaller / coquille Tauri) n'emprunte jamais cette branche.
    """
    _watch_parent_and_exit()  # filet anti-orphelin (cf. fonction)
    _setup_file_logging()  # journal fichier (diagnostic sidecar sans console)
    token = token or os.environ.get("CRM_TOKEN") or secrets.token_urlsafe(32)
    if reload:
        if port == 0:
            port = 8765  # le watcher exige un port fixe (ephemere non rechargeable)
        os.environ["CRM_TOKEN"] = token  # herite par le sous-process recharge
        handshake = {
            "host": host,
            "port": port,
            "token": token,
            "version": version.__version__,
        }
        print(HANDSHAKE_PREFIX + json.dumps(handshake), flush=True)
        root = Path(__file__).resolve().parent.parent  # crm/server.py -> racine projet
        uvicorn.run(
            "crm.server:app",
            host=host,
            port=port,
            reload=True,
            reload_dirs=[str(root / "crm"), str(root / "src")],
            log_level="warning",
            access_log=False,
        )
        return
    try:
        _init_db()
        server, sock, actual_port = create_server(host, port, token)
    except Exception as exc:  # noqa: BLE001
        _signaler_echec_demarrage(exc)
        sys.exit(1)
    _set_process_title(f"Cabinet CRM — Backend (port {actual_port})")
    # Handshake : la coquille (Tauri) lit cette ligne sur stdout pour decouvrir le
    # port effectif et le jeton, puis ouvre la WebView pointant sur l'UI.
    handshake = {
        "host": host,
        "port": actual_port,
        "token": token,
        "version": version.__version__,
    }
    print(HANDSHAKE_PREFIX + json.dumps(handshake), flush=True)
    asyncio.run(server.serve(sockets=[sock]))


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Backend de services du Cabinet CRM.")
    parser.add_argument(
        "--host", default="127.0.0.1", help="Interface d'ecoute (loopback par defaut)."
    )
    parser.add_argument(
        "--port", type=int, default=0, help="Port (0 = ephemere, choisi par l'OS)."
    )
    parser.add_argument(
        "--token", default=None, help="Jeton de session (genere si absent)."
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="DEV : recharge a chaud le code Python (port fixe requis).",
    )
    parser.add_argument(
        "--service",
        action="store_true",
        help=(
            "Mode service de fond : lance le worker tray (icône + boucle scheduler "
            "des rappels) en windowed. Alias de `crm-tray.exe` / `python -m crm.tray` "
            "— conservé pour compat. Sans Uvicorn ni interface graphique."
        ),
    )
    args = parser.parse_args(argv)
    # --service est traité EN PREMIER, avant tout démarrage du serveur FastAPI.
    # NB : le service de fond officiel est `crm-tray.exe` (console=False). Ce
    # flag lance le même worker tray depuis crm-server.exe (utile en dev ou pour
    # un lancement manuel) — mais depuis un exe console=True, donc à éviter en
    # production (préférer crm-tray.exe pour rester invisible).
    if args.service:
        from .tray import run as tray_run

        sys.exit(tray_run())
    run(host=args.host, port=args.port, token=args.token, reload=args.reload)


if __name__ == "__main__":
    main()
