"""
Automate d'etats (State Machine) pour la gestion du cycle de vie des commandes prothetiques.

Workflows supportes :
- 'simple'   : ordered -> delivered -> fitted
- 'complexe' : ordered -> armature_delivered -> armature_fitted -> biscuit_delivered -> biscuit_fitted -> delivered -> fitted

Etats d'exception possibles depuis n'importe quel etat non terminal :
- 'in_retouch' : renvoi au labo (peut revenir a armature_delivered, biscuit_delivered ou delivered)
- 'cancelled'  : annulation finale
"""

from typing import Dict, List, Set, Tuple

# Tous les statuts valides
ALL_STATUSES = {
    "ordered",
    "armature_delivered",
    "armature_fitted",
    "biscuit_delivered",
    "biscuit_fitted",
    "in_retouch",
    "delivered",
    "fitted",
    "cancelled",
}

# Anciennes valeurs vers nouvelles (retrocompatibilite)
STATUS_ALIASES = {
    "commandee": "ordered",
    "essayage_armature": "armature_fitted",
    "essayage_biscuit": "biscuit_fitted",
    "en_retouche": "in_retouch",
    "livree": "delivered",
    "posee": "fitted",
    "annulee": "cancelled",
}

# Graphe des transitions valides par (statut_actuel, type_workflow)
TRANSITIONS: Dict[Tuple[str, str], List[str]] = {
    # --- Workflow Simple ---
    ("ordered", "simple"): ["delivered", "cancelled"],
    ("delivered", "simple"): ["fitted", "in_retouch", "cancelled"],
    ("in_retouch", "simple"): ["delivered", "cancelled"],

    # --- Workflow Complexe ---
    ("ordered", "complexe"): ["armature_delivered", "delivered", "cancelled"],
    ("armature_delivered", "complexe"): ["armature_fitted", "in_retouch", "cancelled"],
    ("armature_fitted", "complexe"): ["biscuit_delivered", "delivered", "in_retouch", "cancelled"],
    ("biscuit_delivered", "complexe"): ["biscuit_fitted", "in_retouch", "cancelled"],
    ("biscuit_fitted", "complexe"): ["delivered", "in_retouch", "cancelled"],
    ("in_retouch", "complexe"): ["armature_delivered", "biscuit_delivered", "delivered", "cancelled"],

    # Common terminal states or fallback
    ("delivered", "complexe"): ["fitted", "in_retouch", "cancelled"],
}


def normalize_status(statut: str) -> str:
    """Normalise le statut vers la convention anglaise canonique."""
    if not statut:
        return "ordered"
    statut_clean = statut.strip().lower()
    return STATUS_ALIASES.get(statut_clean, statut_clean)


def get_allowed_next_statuses(current_statut: str, type_workflow: str = "simple") -> List[str]:
    """Retourne la liste des statuts suivants autorises selon l'automate."""
    st = normalize_status(current_statut)
    wf = (type_workflow or "simple").strip().lower()
    if wf not in ("simple", "complexe"):
        wf = "simple"

    # Statuts terminaux
    if st in ("fitted", "cancelled"):
        return []

    allowed = TRANSITIONS.get((st, wf))
    if allowed is not None:
        return list(allowed)

    # Fallback securise si statut inconnu ou specifique
    if st not in ("fitted", "cancelled"):
        return ["delivered", "fitted", "cancelled"]
    return []


def is_valid_transition(current_statut: str, next_statut: str, type_workflow: str = "simple") -> bool:
    """Verifie si la transition entre `current_statut` et `next_statut` est permise."""
    curr = normalize_status(current_statut)
    nxt = normalize_status(next_statut)

    # Idempotent (meme statut)
    if curr == nxt:
        return True

    allowed = get_allowed_next_statuses(curr, type_workflow)
    return nxt in allowed
