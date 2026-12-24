## Why

Le backend FastAPI utilise actuellement des requêtes SQL brutes (`sqlite3`) directement écrites dans la couche `crm/repo.py` et `crm/db.py`. Bien que fonctionnelle, cette approche manque d'abstraction type-safe, complexifie la maintenance et rend les évolutions de schéma fragiles. 
Afin de consolider le code sans compromettre la stabilité de l'application ni la compatibilité avec l'exécutable PyInstaller (`crm-server.exe`), nous migrons l'accès aux données vers **SQLModel**.

Avant de démarrer cette migration, une couverture de tests automatisés à 100% sur les endpoints FastAPI sera établie pour servir de filet de sécurité absolu contre toute régression. Le mécanisme de sauvegarde locale automatique pré-migration sera pleinement préservé pour garantir **zéro perte de données**.

## What Changes

- **Filet de Sécurité Tests (100% Routers)** : Écriture de tests automatisés d'intégration avec `pytest` et `TestClient` pour couvrir 100% des endpoints d'API (en particulier `documents`, `services`, `jobs` et `prestataires`).
- **Introduction de SQLModel** : Remplacement des requêtes SQL brutes `sqlite3` par des modèles SQLModel type-safe réutilisant les schémas Pydantic.
- **Préservation des Données & Sauvegardes** : Alignement 1:1 des modèles SQLModel avec le schéma SQLite existant (V19) et réutilisation automatique du système `backup_db()` et `_snapshot_before_migration()`.
- **Packaging PyInstaller** : Validation de la compilation du binaire `crm-server.exe` avec SQLModel / SQLAlchemy (100% Python natif).

## Capabilities

### New Capabilities
- `orm-database-access`: Couche d'accès aux données unifiée, typée et sécurisée reposant sur SQLModel et SQLite.

### Modified Capabilities
- Aucune modification de spec fonctionnelle : le comportement fonctionnel de l'API reste rigoureusement identique.

## Impact

- **Code affecté** : `apps/api/crm/db.py`, `apps/api/crm/repo.py`, `apps/api/crm/routers/*`, `apps/api/crm/tests/*`.
- **Dépendances** : Ajout de `sqlmodel` (et transitativement `sqlalchemy`) dans `apps/api/requirements.txt`.
- **Build & Executable** : Mise à jour de `crm-server.spec` pour inclure `sqlmodel` et `sqlalchemy` si nécessaire.
