## Why

Actuellement, les commandes prothétiques (`prosthetic_orders`) et les plans de traitement / prestations (`plans_traitement`, `prestations`) évoluent de manière isolée dans l'application. Cette dissociation entraîne une double saisie pour les praticiens, l'absence de suivi du statut prothétique directement sur le plan de soins du patient, et l'impossibilité de mesurer la marge brute chirurgicale par acte prothétique.

Cette modification établit la liaison fonctionnelle et technique entre les actes de soin et les commandes prothétiques via une relation N-à-N sous-jacente (`prosthetic_order_prestations`), tout en offrant un parcours utilisateur fluide (1-à-1 par défaut) pour commander une prothèse depuis une ligne d'acte et suivre son état d'avancement directement dans le plan de soins. Tous les identifiants techniques (tables, colonnes, champs API, propriétés TypeScript et fonctions) du module sont rédigés strictement en anglais (`prosthetic_orders`).

## What Changes

- **Nouvelle table de jonction `prosthetic_order_prestations`** : Permet d'associer une ou plusieurs prestations (actes) à une commande d'empreinte prothétique (`prosthetic_orders`) (supportant à la fois les couronnes unitaires et les bridges multi-dents).
- **Création de commande depuis le plan de traitement** : Ajout d'une action rapide "Passer commande prothèse" sur chaque ligne d'acte du plan de traitement (`Prestation`), pré-remplissant automatiquement le patient, la nature du travail, les dents et le tableau `prestation_ids`.
- **Badge de statut prothétique sur le plan de soins** : Affichage d'un badge interactif (`[ 📦 EMP-XXXX • Statut ]`) sur les prestations liées à une commande prothétique (propriété `prosthetic_orders`), permettant d'ouvrir la commande en un clic.
- **Support API & Calcul de Marge** : Mise à jour des endpoints backend de prestations et de commandes pour inclure la liste `prestation_ids` et calculer la marge brute chirurgicale (`prestation.montant - order.prix_prestataire`).

## Capabilities

### New Capabilities
- `liaison-commande-prestation`: Gestion de l'association N-à-N entre prestations (actes de soins) et commandes d'empreintes prothétiques, création rapide d'une commande depuis une ligne d'acte du plan de traitement, et affichage du badge de statut prothétique sur le plan de soins.

### Modified Capabilities
- `commandes-empreintes`: Renommage technique en anglais vers `prosthetic_orders`, ajout de la gestion des `prestation_ids` associés aux commandes d'empreintes et calcul de rentabilité/marge.

## Impact

- **Base de données SQLite** : Renommage de la table `commandes_empreintes` en `prosthetic_orders`, et création de la table de jonction `prosthetic_order_prestations` (champs `id`, `order_id`, `prestation_id`, `created_at`).
- **Backend (FastAPI & Repository)** :
  - `apps/api/crm/repo.py` : Entité `ProstheticOrder`, fonctions d'association `link_order_prestations`, `get_orders_for_prestation`, `get_prestations_for_order`.
  - `apps/api/crm/routers/prosthetic_orders.py` & `clinical.py` : Nouveaux champs `prestation_ids` dans les schemas `ProstheticOrderIn` / `Out` et informations prothétiques (`prosthetic_orders`) dans `PrestationOut`.
- **Frontend (React)** :
  - `apps/web/src/api/types.ts` : Interface `ProstheticOrder`, `ProstheticOrderIn`, `ProstheticOrderStatus`.
  - `apps/web/src/screens/PatientDetail.tsx` (ou composants de plan de traitement) : Ajout de l'action rapide de commande et du badge de statut prothétique `EMP-XXXX` sur les lignes de prestation.
  - `apps/web/src/components/commandes/CommandeDialog.tsx` : Prise en charge des `prestation_ids` pré-remplis.
