## Context

Dans le système actuel, les actes cliniques (`prestations`) appartenant aux plans de traitement (`plans_traitement`) d'un patient et les commandes d'empreintes prothétiques (`prosthetic_orders`) transmises aux prothésistes ne sont pas reliées en base de données.
Le praticien doit saisir à nouveau les informations de l'acte lorsqu'il commande une prothèse, et l'avancement de la fabrication n'est pas visible sur le plan de soin.

Conformément à la règle de nommage du projet et l'opportunité de refactoring avant la mise en production, l'ensemble du module est désormais nommé en anglais (`prosthetic_orders`, `ProstheticOrder`).

## Goals / Non-Goals

**Goals:**
- Implémenter la table de jonction N-à-N `prosthetic_order_prestations` (supportant l'association de plusieurs actes à une commande prothétique).
- Permettre la création immédiate d'une commande d'empreinte depuis l'action rapide d'une ligne d'acte (`Prestation`), en pré-remplissant automatiquement l'acte, le patient et la dent.
- Afficher un badge de statut prothétique interactif (`[ 📦 EMP-XXXX • Statut ]`) sur les actes du plan de soin liés à une commande via la propriété `prosthetic_orders`.
- Permettre la navigation bidirectionnelle entre le plan de traitement et le carnet de commandes.

**Non-Goals:**
- La modification automatique du tarif du prothésiste en fonction de l'acte (la saisie du montant labo reste sous le contrôle de l'utilisateur).
- La facturation séparée des éléments d'un bridge au prothésiste.

## Decisions

### 1. Renommage du Module & Structure N-à-N (`prosthetic_orders` & `prosthetic_order_prestations`)
- **Choix** : Renommage de la table `commandes_empreintes` en `prosthetic_orders` et création de la table de jonction `prosthetic_order_prestations(id, order_id, prestation_id, created_at)`.
- **Raison** : Respect des standards techniques en anglais pour un module pas encore en production, et flexibilité N-à-N pour les bridges multi-dents.

### 2. Flux de création pré-rempli depuis le Plan de Traitement
- **Choix** : Clic sur l'action "Commander prothèse" d'un acte -> Ouverture du `CommandeDialog` avec `prestation_ids = [prestation.id]`, `patient_id`, `nature_travail = prestation.libelle`, `dents = prestation.dents`.
- **Raison** : Supprime la saisie redondante pour l'utilisateur tout en lui permettant d'ajuster les détails avant validation.

### 3. Modèle d'affichage du Badge de Statut
- **Choix** : Enrichissement du type `PrestationOut` backend pour inclure `prosthetic_orders: list[ProstheticOrderSummary]` avec les propriétés `order_id`, `order_reference`, `order_status`.
- **Raison** : Permet au composant de liste d'actes du plan de soin d'afficher immédiatement le badge d'avancement sans requêtes HTTP supplémentaires.

## Risks / Trade-offs

- **Risk**: Migration de table `commandes_empreintes` -> `prosthetic_orders`.
  - *Mitigation*: Migration idempotente `ALTER TABLE commandes_empreintes RENAME TO prosthetic_orders` exécutée automatiquement dans `_migrate(conn)`.
