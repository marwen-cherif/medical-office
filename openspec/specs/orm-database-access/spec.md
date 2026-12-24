# orm-database-access

## Purpose
Spécification du modèle de données et de l'accès à la base de données SQLite via SQLModel et SQLAlchemy dans l'API CRM.

## Requirements

### Requirement: Couverture de tests à 100% sur les endpoints d'API
Le système MUST disposer d'une suite de tests automatisés couvrant 100% des endpoints d'API FastAPI avant et pendant la migration de la couche de base de données.

#### Scenario: Validation des endpoints avant refactoring
- **WHEN** la commande de test `pytest --cov=crm/routers` est exécutée
- **THEN** tous les endpoints d'API renvoient des réponses conformes et la couverture des routers atteint 100%.

### Requirement: Accès typé aux données via SQLModel
Le système MUST exécuter les requêtes de lecture et d'écriture en base de données SQLite à travers des modèles SQLModel typés.

#### Scenario: Lecture et écriture d'une fiche patient via SQLModel
- **WHEN** un contrôleur d'API interroge ou modifie un patient via le repository SQLModel
- **THEN** la donnée est lue/écrite dans SQLite de manière type-safe sans altérer les colonnes ni les types de données existants.

### Requirement: Préservation intégrale et sauvegarde automatique des données
Le système MUST exécuter une sauvegarde automatique pré-migration de la base SQLite avant toute modification de schéma ou de couche d'accès aux données.

#### Scenario: Sauvegarde pré-migration automatique au démarrage
- **WHEN** l'application démarre avec la nouvelle couche de données
- **THEN** une copie intégrale de la base de données est créée dans `backups/pre-migration/` avant l'application de toute modification.
