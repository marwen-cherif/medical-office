# Proposal

## Why

Le praticien veut sortir de l'application une liste de patients selon le filtre affiché, d'abord pour relancer les impayés : qui doit de l'argent, combien, et comment le joindre. Aujourd'hui, il doit ouvrir les fiches une par une.

En préparant cet export, on a constaté que le filtre « Avec impayés » est incomplet : il ne regarde que les notes d'honoraires et ignore les actes non réglés. Sur une sauvegarde locale, 95 patients doivent de l'argent, mais le filtre n'en montre que 76. Exporter cette liste telle quelle donnerait un fichier de relance faux.

## What Changes

- **Bouton « Exporter » sur l'écran Patients** : écrit un fichier Excel des patients correspondant à la recherche et au filtre en cours, toutes pages confondues, puis l'ouvre.
- **Montant des impayés par patient** dans le fichier, à côté de l'identité et des coordonnées.
- **Correction du filtre « Avec impayés »** : il retient tout patient ayant un reste à payer, sur une note d'honoraires **ou** sur un acte. Le compteur « patients avec impayés » du tableau de bord utilise la même règle et augmentera donc aussi (de 76 à 95 sur la sauvegarde locale). Aucun montant enregistré ne change.

## Capabilities

### New Capabilities
- `liste-patients`: filtrage de la liste des patients (dont la définition d'un patient avec impayés) et export de la liste filtrée vers Excel.

### Modified Capabilities

Aucune.

## Impact

- **Base de données** : aucun changement de schéma, aucune migration. La mise à jour depuis la 1.4.3 n'est pas affectée.
- **Backend** : `crm/repo.py` (filtre des impayés, montant par patient), `crm/routers/patients.py` (nouvelle route `POST /api/patients/export`), nouveau module d'écriture du classeur.
- **Frontend** : `screens/Patients.tsx`, `hooks/patients.ts`, contrat TypeScript régénéré.
- **Dépendances** : aucune nouvelle (`openpyxl` est déjà embarqué pour l'export des actes).
- **Données personnelles** : le fichier contient des noms, des coordonnées et des dettes, en clair, dans le dossier `exports/` à côté de l'application.
