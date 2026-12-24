# Design

## Context

- L'export Excel existe déjà pour le référentiel d'actes et les catégories : le backend écrit dans `exports/`, ouvre le fichier avec Excel et renvoie son chemin. Ce choix est imposé par la fenêtre Tauri, qui ne déclenche pas les téléchargements de type navigateur.
- Deux sources portent la dette : `paiements` (notes) et `prestations` (actes). `repo._creances_union` les réunit déjà pour l'écran Finances. Le filtre `impayes` de `repo._patient_filter_clause` ne lit que `paiements`.
- La base du client est en 1.4.3 et devra passer directement à cette version (voir proposal.md, Impact).

## Goals / Non-Goals

**Goals:**
- Une seule définition de l'impayé pour le filtre, le montant exporté, le tableau de bord et Finances.
- Aucun changement de schéma.

**Non-Goals:**
- Nouveaux filtres (période, montant minimum, ancienneté de la dette).
- Choix des colonnes par l'utilisateur, export CSV ou PDF.
- Détail des actes et des notes impayés, ligne de total dans le fichier.
- Affichage du montant dû dans la liste à l'écran.
- Correction du filtre dans la branche 1.4.3.1.

## Decisions

**1. Le filtre et le montant s'appuient sur `_creances_union`.**
Le filtre devient `id IN (SELECT p_id FROM (<union>))`. Une nouvelle fonction `unpaid_by_patient(conn) -> dict[int, float]` somme `reste` par patient sur la même union. Le filtre, le montant et le total de Finances concordent donc par construction.
*Alternative écartée* : appeler `solde_patient` pour chaque patient. Cela fait deux requêtes par ligne, et cette fonction soustrait les trop-perçus au lieu d'additionner les restes.

**2. Route `POST /api/patients/export`, corps `{search, filtre}`, réponse `{path, count}`.**
Même forme que `POST /api/actes/export`. La recherche passe dans le corps et non dans l'URL, car elle contient un nom de patient. La route réutilise `repo.list_patients(limit=None)`, donc l'ordre et le filtrage sont ceux de l'écran.

**3. Un module `crm/export_patients.py` construit le classeur.**
Il suit `crm/import_actes.py` (en-tête en gras et figée, largeurs fixes, `openpyxl` importé à l'usage). Il est importé statiquement par `routers/patients.py` : PyInstaller le détecte sans modifier `crm-server.spec`.
*Alternative écartée* : fusionner les trois exports dans une fonction commune. Cela toucherait deux routes qui marchent en production, sans gain pour l'utilisateur.

**4. Nettoyage des textes à l'écriture.**
`openpyxl` transforme un texte commençant par « = » en formule et lève une erreur sur un caractère de contrôle ; les deux ont été vérifiés avec la version 3.1.5. Les cellules de texte sont donc écrites en type texte, après retrait des caractères interdits (`ILLEGAL_CHARACTERS_RE`).

**5. Types des cellules.**
Impayés est un nombre au format `#,##0.000` : trois décimales, comme `format_montant` et l'affichage en dinars. La date de naissance est une vraie date au format `DD/MM/YYYY` ; si la valeur en base n'est pas une date ISO valide ou est antérieure à 1900 (non gérée par Excel), elle est écrite telle quelle. Le téléphone est du texte, pour garder le « + » et les zéros.

**6. Seul le téléphone principal est exporté**, celui que montre déjà la liste.

**7. Le contrat d'API reçoit uniquement la nouvelle route.**
`openapi.json` et `schema.d.ts` étaient déjà en retard sur le backend (rappels, commandes d'empreintes). Une régénération complète modifierait des types sans rapport avec cet export ; seuls la route et ses deux schémas sont donc ajoutés, à partir du contrat généré.

## Risks / Trade-offs

- [Le nombre de « patients avec impayés » augmente après la mise à jour et peut surprendre] → l'annoncer au client dans les notes de version ; aucun montant ne change.
- [Le fichier contient des données personnelles en clair, et les exports s'accumulent dans `exports/`] → le chemin est affiché à chaque export ; les notes de la fiche sont exclues ; la suppression reste manuelle, comme pour les exports existants.
- [En accès réseau, le fichier s'ouvre sur le poste qui héberge l'application, pas sur celui du navigateur] → limite déjà présente pour les autres exports, conservée.

## Migration Plan

Aucune migration. Un retour en arrière ne demande aucune action sur les données.
