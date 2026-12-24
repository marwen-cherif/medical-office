## 1. Base de Données & Couche Répertoire Backend

- [x] 1.1 Ajouter la table de jonction `prosthetic_order_prestations` (champs `id`, `order_id`, `prestation_id`, `created_at`) dans `apps/api/crm/db.py` et la migration associée.
- [x] 1.2 Ajouter les fonctions de gestion d'association `link_order_prestations`, `get_orders_for_prestation`, et `get_prestations_for_order` dans `apps/api/crm/repo.py`.
- [x] 1.3 Mettre à jour `create_commande_empreinte` pour recevoir et enregistrer le tableau `prestation_ids` associés.

## 2. API FastAPI & Schémas Pydantic

- [x] 2.1 Mettre à jour les modèles `CommandeEmpreinteIn` / `Out` dans `apps/api/crm/routers/commandes_empreintes.py` avec le champ `prestation_ids`.
- [x] 2.2 Enrichir `PrestationOut` dans `apps/api/crm/routers/clinical.py` pour retourner la liste des commandes prothétiques associées (`prosthetic_orders` contenant `order_id`, `order_reference`, `order_status`).

## 3. Interface Utilisateur & Composants React

- [x] 3.1 Mettre à jour les types TypeScript dans `apps/web/src/api/types.ts` avec `prestation_ids` et `prosthetic_orders`.
- [x] 3.2 Ajouter l'action rapide "Passer commande prothèse" sur chaque ligne de prestation prothétique dans le plan de soins du patient.
- [x] 3.3 Pré-remplir `CommandeDialog.tsx` avec l'acte, la dent et le tableau `prestation_ids` lors du déclenchement depuis le plan de soins.
- [x] 3.4 Afficher le badge interactif de statut prothétique (`[ 📦 EMP-XXXX • Statut ]`) sur les prestations liées dans le plan de soins.

## 4. Tests & Validation

- [x] 4.1 Écrire des tests unitaires backend dans `apps/api/crm/tests/test_commandes_empreintes.py` et `test_clinical_api.py` pour vérifier la liaison N-à-N.
- [x] 4.2 Vérifier le type-checking frontend (`npm run typecheck`) et la suite complète de tests (`pytest`).
