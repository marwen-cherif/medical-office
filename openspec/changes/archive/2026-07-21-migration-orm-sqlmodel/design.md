## Context

L'application FastAPI du backend accède actuellement à une base de données SQLite locale (`data/cabinet.db`) via le module standard `sqlite3` et des requêtes SQL manuelles compilées dans `crm/repo.py` et `crm/db.py`. L'application est empaquetée sous forme d'exécutable sidecar (`crm-server.exe`) via PyInstaller.

Pour moderniser cette couche sans casser le packaging Windows ni risquer de corrompre les données existantes, nous faisons le choix d'intégrer **SQLModel** (qui associe Pydantic v2 et SQLAlchemy 2.0). 

Avant d'entamer les modifications de code de la base de données, la suite de tests unitaires/d'intégration de l'API FastAPI sera amenée à une couverture de 100% sur l'ensemble des routers HTTP pour servir de filet de sécurité absolu.

## Goals / Non-Goals

**Goals:**
- Compléter la suite de tests automatisés (`pytest`) pour atteindre 100% de couverture sur les routers FastAPI (`crm/routers/`).
- Remplacer l'exécution directe de SQL brut dans `crm/repo.py` par une couche ORM type-safe avec **SQLModel**.
- Conserver 100% des données existantes en réutilisant le mécanisme d'état et de sauvegarde pré-migration (`backup_db()` et `_snapshot_before_migration()`).
- Conserver une compatibilité totale avec PyInstaller pour la génération du binaire `crm-server.exe`.

**Non-Goals:**
- Pas de migration vers un moteur de base de données client-serveur externe (ex. PostgreSQL/MySQL). SQLite reste la base locale unique.
- Pas de refonte de l'interface utilisateur ni des contrats API endpoints (les payloads JSON et status codes HTTP restent strictement inchangés).

## Decisions

### 1. Choix de SQLModel plutôt que Prisma Python
- **Décision** : Adopter SQLModel.
- **Raison** : Contrairement à Prisma Python qui instancie un binaire de moteur Rust séparé (`query-engine.exe`), SQLModel est 100% Python natif. Il s'intègre naturellement dans un projet FastAPI/Pydantic et s'empaquète sans difficulté dans PyInstaller (`crm-server.exe`).

### 2. Filet de Sécurité Préalable (Tests à 100%)
- **Décision** : Rédiger tous les tests d'intégration d'endpoints manquants (particulièrement `documents.py` et `service.py`) avant de modifier une seule ligne du repository DB.
- **Raison** : Les tests d'endpoints valident les contrats d'API de l'extérieur. Si tous les tests passent avant et après la migration vers SQLModel, la garantie de non-régression est absolue.

### 3. Conservation du Schéma V19 et Sauvegarde Automatique
- **Décision** : Aligner les classes `SQLModel` champ pour champ avec les tables SQLite V19 existantes. S'appuyer sur `backup_db()` et `_snapshot_before_migration()` lors de la mise à jour du schéma.
- **Raison** : Évite tout risque de perte ou d'incompatibilité de données lors de la mise à jour de l'application chez les utilisateurs.

## Risks / Trade-offs

- **[Risque] Différence de types entre les datatypes SQLite et SQLModel** → *Atténuation* : Mapper explicitement les types SQLite (ex: timestamps au format texte ISO, JSON stocké sous forme de chaîne TEXT) dans les annotations SQLModel.
- **[Risque] Verrous SQLite lors d'accès concurrents avec sessions SQLModel** → *Atténuation* : Réutiliser le `PRAGMA busy_timeout = 5000` et s'assurer que chaque requête FastAPI gère correctement l'ouverture et la fermeture des sessions (`with Session(engine) as session:`).
- **[Risque] Omission de paquets dans le spec PyInstaller** → *Atténuation* : Ajouter `sqlmodel` et `sqlalchemy` aux `collect_all` dans `crm-server.spec` et tester le build `.exe` en phase finale.

## Migration Plan

1. **Étape 1** : Rédiger les tests d'intégration FastAPI manquants (`crm/tests/test_documents_api.py`, `test_service.py`, etc.) pour atteindre 100% de couverture sur les routers.
2. **Étape 2** : Ajouter `sqlmodel` aux dépendances (`requirements.txt`).
3. **Étape 3** : Définir les modèles `SQLModel` (dans `crm/models.py`) correspondant aux tables SQLite existantes (`Patient`, `Document`, `Paiement`, `CommandeEmpreinte`, `Rappel`, `Prestataire`, etc.).
4. **Étape 4** : Refactoriser progressivement `crm/repo.py` pour utiliser les sessions SQLModel au lieu des curseurs SQL bruts `sqlite3`.
5. **Étape 5** : Lancer la suite de tests complète et vérifier que 100% des tests passent.
6. **Étape 6** : Compiler le sidecar `pnpm build` (`crm-server.exe`) et valider l'exécution autonome.
