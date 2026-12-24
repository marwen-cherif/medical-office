## 1. Filet de Sécurité - Tests d'Intégration (Target 100% Routers)

- [x] 1.1 Écrire les tests d'intégration manquants pour `crm/routers/documents.py` (couverture actuelle 29%)
- [x] 1.2 Écrire les tests d'intégration manquants pour `crm/service.py` (couverture actuelle 13%)
- [x] 1.3 Écrire les tests d'intégration pour `crm/routers/prestataires.py` et `crm/routers/jobs.py`
- [x] 1.4 Exécuter la suite complète de tests `pytest --cov=crm` et vérifier le taux de couverture globale (cible 100% sur routers)

## 2. Intégration de SQLModel & Définition des Modèles

- [x] 2.1 Ajouter `sqlmodel` et `sqlalchemy` dans `apps/api/requirements.txt`
- [x] 2.2 Créer le fichier `crm/models.py` définissant les entités SQLModel (`Patient`, `Document`, `Paiement`, `Prestataire`, `Rappel`, `CommandeEmpreinte`, etc.) en alignement 1:1 avec le Schéma V19
- [x] 2.3 Raccorder l'Engine SQLModel à la connexion SQLite existante dans `crm/db.py` tout en préservant `backup_db()` et `_snapshot_before_migration()`

## 3. Refactoring de la Couche Repository & API

- [x] 3.1 Migrer les fonctions CRUD de `crm/repo.py` (Patients, Documents, Paiements) pour utiliser les sessions SQLModel
- [x] 3.2 Migrer les fonctions CRUD de `crm/repo.py` (Prestataires, Commandes Empreintes, Rappels) pour utiliser les sessions SQLModel
- [x] 3.3 Mettre à jour les dépendances de requêtes FastAPI dans `crm/routers/` pour injecter la session SQLModel

## 4. Validation & Build PyInstaller

- [x] 4.1 Re-lancer l'intégralité de la suite de tests `pytest` et valider zéro régression
- [x] 4.2 Mettre à jour `crm-server.spec` pour inclure `sqlmodel` et `sqlalchemy` dans la collecte PyInstaller
- [x] 4.3 Exécuter `pnpm build` et valider la génération et le fonctionnement du sidecar `crm-server.exe`
