# Spec Delta

## Purpose

Permettre au praticien de retrouver un groupe de patients par recherche et par filtre, puis d'exporter ce groupe vers Excel avec le montant que chacun doit encore, notamment pour relancer les impayés.

## ADDED Requirements

### Requirement: Définition d'un patient avec impayés

Le filtre « Avec impayés » SHALL retenir tout patient dont le reste à payer est strictement positif, que ce reste provienne d'une note d'honoraires ou d'un acte. Le compteur « patients avec impayés » du tableau de bord SHALL appliquer la même définition.

#### Scenario: Patient qui doit uniquement un acte

- **WHEN** un patient a un acte non réglé et aucune note d'honoraires en attente
- **THEN** il apparaît dans la liste filtrée « Avec impayés »
- **AND** il est compté dans « patients avec impayés » du tableau de bord

#### Scenario: Patient qui doit uniquement une note d'honoraires

- **WHEN** un patient a une note d'honoraires en attente ou réglée partiellement, et aucun acte dû
- **THEN** il apparaît dans la liste filtrée « Avec impayés »

#### Scenario: Patient à jour

- **WHEN** toutes les notes et tous les actes d'un patient sont soldés, ou que ses seuls actes ont un montant nul
- **THEN** il n'apparaît pas dans la liste filtrée « Avec impayés »

### Requirement: Export de la liste filtrée

L'écran Patients SHALL proposer une action « Exporter » qui écrit un fichier Excel (`.xlsx`) contenant tous les patients correspondant à la recherche et au filtre en cours, toutes pages confondues, dans le même ordre que la liste. Le fichier SHALL être ouvert automatiquement et son emplacement affiché.

#### Scenario: Export des patients avec impayés

- **WHEN** l'utilisateur choisit le filtre « Avec impayés » puis clique sur « Exporter »
- **THEN** le fichier contient uniquement les patients ayant un reste à payer
- **AND** le nombre de lignes est égal au total affiché sous la liste

#### Scenario: Export de plusieurs pages

- **WHEN** la liste filtrée tient sur plusieurs pages et que l'utilisateur exporte depuis l'une d'elles
- **THEN** le fichier contient les patients de toutes les pages

#### Scenario: Recherche et filtre combinés

- **WHEN** l'utilisateur a saisi une recherche et choisi un filtre
- **THEN** le fichier contient uniquement les patients qui répondent aux deux

#### Scenario: Liste vide

- **WHEN** aucun patient ne correspond à la recherche et au filtre
- **THEN** l'action « Exporter » est désactivée

### Requirement: Contenu du fichier exporté

Le fichier SHALL contenir une ligne par patient avec les colonnes Nom, Prénom, Date de naissance, Téléphone, Email, Adresse et Impayés. Les notes de la fiche patient SHALL NOT figurer dans le fichier, car elles peuvent contenir des informations médicales.

#### Scenario: Coordonnées manquantes

- **WHEN** un patient n'a pas de téléphone, d'email, d'adresse ou de date de naissance
- **THEN** sa ligne est présente et la cellule correspondante est vide

#### Scenario: Notes de la fiche

- **WHEN** un patient exporté a des notes sur sa fiche
- **THEN** leur texte n'apparaît nulle part dans le fichier

### Requirement: Montant des impayés par patient

La colonne Impayés SHALL contenir, sous forme de nombre exploitable dans Excel, la somme des restes à payer du patient sur ses notes d'honoraires et ses actes. Elle SHALL être présente quel que soit le filtre et valoir 0 pour un patient à jour.

#### Scenario: Patient devant une note et un acte réglé en partie

- **WHEN** un patient doit 100 sur une note et a réglé 50 sur un acte de 80
- **THEN** sa colonne Impayés vaut 130

#### Scenario: Cohérence avec le reste du logiciel

- **WHEN** l'utilisateur exporte tous les patients
- **THEN** la somme de la colonne Impayés est égale au total des créances de l'écran Finances sans filtre de période

### Requirement: Robustesse de l'export

Une donnée inhabituelle dans une fiche SHALL NOT empêcher l'export ni être interprétée comme une formule par Excel. Si le fichier ne peut pas être écrit, l'application SHALL afficher un message expliquant la cause.

#### Scenario: Texte commençant par le signe égal

- **WHEN** le nom ou l'adresse d'un patient commence par « = »
- **THEN** la cellule affiche ce texte tel quel, sans calcul

#### Scenario: Caractère invisible collé dans une fiche

- **WHEN** l'adresse d'un patient contient un caractère de contrôle refusé par Excel
- **THEN** l'export aboutit et ce caractère est retiré de la cellule

#### Scenario: Dossier d'export non inscriptible

- **WHEN** le fichier ne peut pas être écrit dans le dossier d'export
- **THEN** l'application affiche un message d'erreur donnant la cause
- **AND** aucune donnée de l'application n'est modifiée
