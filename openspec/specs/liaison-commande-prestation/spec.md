# liaison-commande-prestation

## Purpose
Spécification fonctionnelle et technique de la liaison N-à-N entre les actes de soin (`prestations`), les plans de traitement et les commandes d'empreintes prothétiques (`prosthetic_orders`).

## Requirements

### Requirement: Liaison N-à-N entre Prestations et Commandes Prothétiques
Le système SHALL enregistrer les associations entre les actes de soin (`prestations`) et les commandes prothétiques (`prosthetic_orders`) dans la table de jonction `prosthetic_order_prestations` (avec les colonnes `id`, `order_id`, `prestation_id`, `created_at`).

#### Scenario: Association de prestations à une commande d'empreinte
- **WHEN** le praticien crée ou met à jour une commande d'empreinte prothétique en spécifiant le tableau `prestation_ids`
- **THEN** le système SHALL insérer ou mettre à jour les enregistrements correspondants dans la table `prosthetic_order_prestations`

### Requirement: Action rapide de commande depuis la ligne d'acte
Le système SHALL fournir un bouton d'action rapide "Passer commande prothèse" sur chaque ligne de prestation prothétique du plan de traitement.

#### Scenario: Pré-remplissage du formulaire de commande depuis un acte
- **WHEN** le praticien clique sur l'action "Passer commande prothèse" d'une prestation
- **THEN** le système SHALL ouvrir le dialogue de création de commande pré-rempli avec le patient, la nature du travail correspondant au libellé de l'acte, la dent et le tableau `prestation_ids`

### Requirement: Affichage du badge de statut prothétique sur le plan de soins
Le système SHALL afficher un badge interactif de statut prothétique sur les lignes de prestations liées à une commande d'empreinte dans le plan de soins du patient via la propriété `prosthetic_orders`.

#### Scenario: Consultation du statut prothétique d'une prestation
- **WHEN** le praticien consulte le plan de soins d'un patient comportant une prestation liée à une commande d'empreinte `EMP-0042`
- **THEN** le système SHALL afficher un badge interactif comportant la référence `EMP-0042` (`order_reference`) et son statut actuel (`order_status`), et autoriser l'ouverture de la commande au clic sur le badge
