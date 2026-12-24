# prosthetic-orders

## Purpose
Spécification fonctionnelle et technique du module de suivi des commandes d'empreintes et prothèses (`prosthetic_orders`).

## Requirements

### Requirement: Création et enregistrement d'une commande d'empreinte / prothèse (ProstheticOrder)
Le système SHALL permettre la création d'une commande d'empreinte ou de prothèse (`prosthetic_orders`) associée à un patient et à un prestataire (laboratoire de prothèse). La commande enregistre la date de prise d'empreinte, le type de workflow (`simple` ou `complexe`), la nature du travail, le matériau, la teinte, la marque d'implant optionnelle, la liste des dents (notation FDI), le coût prothésiste (`prix_prestataire`), le lien du cas 3Shape Communicate (`lien_3shape`), le délai de livraison saisi en jours et calcule la date d'estimation de livraison (`date_empreinte + delai_jours`), modifiable manuellement.

#### Scenario: Création valide avec calcul du délai, lien 3Shape et génération de dépense
- **WHEN** l'utilisateur remplit le formulaire de création de commande avec le patient, le prestataire, un délai de 7 jours, un prix prestataire de 120.00 € et l'URL 3Shape "https://portal.3shapecommunicate.com/case/view/12345"
- **THEN** le système enregistre la commande dans `prosthetic_orders` avec la date d'estimation de livraison égale à `date_empreinte + 7 jours`, stocke la propriété `lien_3shape`, crée une entrée dans la table `depenses` associée au prestataire avec le statut `en_attente`, et retourne la commande créée.

#### Scenario: Saisie interactive des dents concernées
- **WHEN** l'utilisateur clique sur les dents 16 et 21 dans le composant de sélection dentaire (`ToothSelector`)
- **THEN** le système met à jour la valeur du champ `dents` sous forme de liste séparée par des virgules ("16, 21").

### Requirement: Suivi des étapes du cycle de vie et essayages intermédiaires
Le système SHALL gérer les transitions d'état d'une commande selon son type de workflow. Pour un workflow simple : `commandee`, `livree`, `posee`, `annulee`. Pour un workflow complexe : `commandee`, `essayage_armature`, `essayage_biscuit`, `livree`, `posee`. Le passage au statut `livree` SHALL horodater la propriété `date_livraison_reelle`. Le passage au statut `posee` SHALL horodater la propriété `date_pose`.

#### Scenario: Passage par les étapes d'essayage d'un travail complexe
- **WHEN** l'utilisateur avance l'état d'une commande complexe au statut `essayage_armature` puis `essayage_biscuit`
- **THEN** le système met à jour le statut courant et permet d'enregistrer les remarques d'essayage avant la livraison finale.

#### Scenario: Passage d'une commande à l'état Livrée
- **WHEN** l'utilisateur clique sur le bouton "Livrer" d'une commande en cours
- **THEN** le système met à jour le statut de la commande à `livree` et enregistre la date courante dans `date_livraison_reelle`.

### Requirement: Gestion des retouches et réfections laboratoire
Le système SHALL permettre de passer une commande au statut `en_retouche` lorsqu'un travail livré ou essayé nécessite un ajustement par le laboratoire. Le système enregistre alors le motif de retouche (`motif_retouche`), la date de renvoi au labo (`date_renvoi_labo`) et la nouvelle date d'estimation de livraison.

#### Scenario: Signalement d'une retouche de teinte ou d'occlusion
- **WHEN** le praticien indique qu'une prothèse nécessite une retouche avec le motif "Ajuster teinte A2 vers A3" et un délai supplémentaire de 4 jours
- **THEN** le système passe la commande au statut `en_retouche`, enregistre le motif et calcule la nouvelle date d'estimation de livraison.

### Requirement: Tableau de bord Statistiques, Ponctualité et Score Qualité des Prestataires (sur 100%)
Le système SHALL calculer et exposer des indicateurs de performance pour chaque laboratoire prestataire : le taux de ponctualité (% des commandes livrées à ou avant la date d'estimation), le délai moyen réel de livraison (en jours), le taux de retouche (%), le montant total des engagements financiers, ainsi qu'un **Score Qualité Global sur 100%** calculé dynamiquement.

Le Score Qualité Global (%) combine la ponctualité ajustée avec bonus d'avance/malus de retard ($I_{\text{délai}}$) et la qualité au fauteuil sans retouche/réfection ($I_{\text{qualité}}$) :
$$\text{Score Global (\%)} = \min\left(\text{max\_score}, \left(\text{weight\_delai} \times I_{\text{délai}} + \text{weight\_qualite} \times I_{\text{qualité}}\right) \times 100\right)$$

Tous les paramètres du calcul SHALL être configurables dans la section `[prestataire_score]` du fichier `config.ini` :
- `weight_delai` (défaut `0.50`) et `weight_qualite` (défaut `0.50`)
- Scale Délais : `bonus_avance_2j` (`1.15`), `bonus_avance_1j` (`1.05`), `normal_a_temps` (`1.00`), `malus_retard_leger` (`0.70`), `malus_retard_moyen` (`0.30`), `malus_retard_critique` (`0.00`)
- Scale Qualité : `coeff_sans_retouche` (`1.00`), `coeff_retouche_mineure` (`0.60`), `coeff_refection` (`0.00`)
- Plafond : `max_score` (`100.0`)

#### Scenario: Consultation des statistiques et du score d'un laboratoire
- **WHEN** l'utilisateur consulte le tableau de bord des statistiques prestataires dans le Carnet de Commandes
- **THEN** le système affiche le taux de ponctualité, le délai moyen réel, le taux de retouche, et le Score Qualité en % avec un badge de statut de confiance (Excellent $\ge 90\%$, Conforme $\ge 75\%$, Satisfaisant $\ge 60\%$, À Surveiller $< 60\%$).


### Requirement: Interfaçage & Accès rapide aux cas 3Shape Communicate
Le système SHALL fournir un accès direct par lien profond (Deep-Link / URL Web) au cas 3Shape Communicate (`lien_3shape`) depuis les lignes du Carnet de Commandes et depuis l'onglet "Empreintes & Couronnes" de la fiche patient.

#### Scenario: Ouverture du cas 3Shape depuis l'interface
- **WHEN** l'utilisateur clique sur le bouton "Ouvrir 3Shape" associé à une commande ayant une URL 3Shape valide
- **THEN** le système ouvre l'URL dans une nouvelle fenêtre du navigateur Web sur Desktop ou déclenche l'application mobile 3Shape Communicate sur appareil mobile.

### Requirement: Traitement par lot (Bulk Action) pour la réception des colis
Le système SHALL permettre la sélection multiple de commandes dans le Carnet de Commandes globale et proposer une action par lot "Marquer sélection comme LIVRÉE" pour mettre à jour simultanément plusieurs commandes lors de la réception de colis.

#### Scenario: Réception simultanée de 3 colis
- **WHEN** l'utilisateur sélectionne 3 commandes avec le statut `commandee` et clique sur "Marquer sélection comme LIVRÉE"
- **THEN** le système met à jour les 3 commandes sélectionnées au statut `livree` avec la date courante et affiche une notification de succès confirmant le traitement des 3 éléments.

### Requirement: Carnet de Commandes Globale filtrable
Le système SHALL afficher une page dédiée "Carnet de Commandes" listant l'ensemble des commandes du cabinet avec des filtres par prestataire, par statut, par recherche du nom du patient, et par plage de dates.

#### Scenario: Filtrage des commandes par statut
- **WHEN** l'utilisateur filtre le Carnet de Commandes par le statut `commandee`
- **THEN** le système affiche uniquement les commandes en attente de livraison.

### Requirement: Consultation des travaux sur la fiche Patient & Navigation Prestataire
Le système SHALL afficher un onglet "Empreintes & Couronnes" sur la fiche du patient (`PatientDetail`), listant l'ensemble des commandes de ce patient avec indication du prestataire, des dents, de la nature du travail, du statut (incluant retouches/essayages), de l'historique complet d'avancement de la commande, de l'accès 3Shape et du prix prestataire (coût de prothèse). Le nom du laboratoire prestataire SHALL être un lien cliquable redirigeant vers sa fiche détaillée (`/prestataires/:id`).

#### Scenario: Visualisation des engagements prothétiques d'un patient avec accès 3Shape et lien Prestataire
- **WHEN** l'utilisateur navigue sur l'onglet "Empreintes & Couronnes" de la fiche d'un patient
- **THEN** le système affiche l'historique d'avancement étape par étape des travaux prothétiques du patient avec le nom du laboratoire sous forme de lien cliquable vers sa fiche, la ligne de coût prothésiste engagé et le bouton d'accès au cas 3Shape Communicate si présent.

### Requirement: Composant de sélection dentaire réutilisable ToothSelector
Le système SHALL exposer le composant `ToothSelector` (refactoring du composant Odontogramme) permettant une sélection multiple interactive des dents permanentes ou temporaires (notation FDI) avec bascule adulte/enfant.

#### Scenario: Utilisation du ToothSelector dans un formulaire
- **WHEN** un composant parent utilise `ToothSelector` avec une valeur initiale de dents `["16"]`
- **THEN** le composant affiche la dent 16 en surbrillance active et déclenche le callback `onChange` lorsqu'une autre dent est cliquée.
