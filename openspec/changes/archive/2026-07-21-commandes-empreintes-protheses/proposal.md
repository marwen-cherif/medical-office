## Why

Le cabinet dentaire a besoin de suivre la réalisation des empreintes dentaires et des prothèses (couronnes, inlays/onlays, bridges, prothèses amovibles) confiées aux laboratoires de prothèse prestataires. Actuellement, il n'existe pas de suivi centralisé pour savoir quelles empreintes sont en cours chez un prestataire, l'état des essayages intermédiaires, les retouches nécessaires, la ponctualité des laboratoires, ni la traçabilité des engagements financiers générés auprès de chaque prestataire.

Ce nouveau module "Carnet de Commandes d'Empreintes & Prothèses", activable par Feature Flag dans le paramétrage des fonctionnalités, permet de gérer le flux complet des commandes d'empreintes (travaux simples ou multi-étapes avec essayages), de gérer les retouches labo, de mesurer la ponctualité et la qualité des laboratoires, d'interfacer les cas 3Shape Communicate via lien profond (Deep-Link) et de suivre les engagements financiers directement sur la fiche du patient et dans un carnet dédié.

## What Changes

- **Feature Flag & Administration** : Ajout d'une option d'activation `commandes_empreintes_enabled` dans le tableau de paramétrage des fonctionnalités (`Paramétrage` > `Fonctionnalités`), conditionnant l'affichage du menu latéral "Carnet de Commandes" et de l'onglet patient.
- **Gestion des Commandes d'Empreintes & Prothèses (Backend & DB)** : Création de la table SQLite `commandes_empreintes` liée à `patients`, `prestataires` et `depenses`, incluant les champs de workflow multi-étapes, de retouches et de lien 3Shape (`lien_3shape`).
- **Workflow Multi-Étapes & Essayages Intermédiaires** : Prise en charge des travaux simples ou complexes avec étapes d'essayage (`essayage_armature`, `essayage_biscuit`, `livree_definitive`).
- **Gestion des Retouches & Réfections** : Suivi des pièces renvoyées au labo pour ajustement (`en_retouche`), enregistrement du motif de retouche et calcul de la nouvelle date d'estimation.
- **Tableau de Bord Statistiques & Ponctualité Prestataires** : Calcul automatique du taux de ponctualité (% livraisons à temps), du délai moyen réel de livraison, du taux de retouche et du total financier engagé par laboratoire.
- **Lien Profond & Interfaçage 3Shape Communicate** : Prise en charge des liens direct/deep-links 3Shape (`lien_3shape`) pour ouvrir le cas 3D dans le navigateur ou l'application mobile 3Shape Communicate.
- **Génération & Traçabilité des Dépenses Prestataires** : Chaque création de commande d'empreinte avec un coût prothésiste (`prix_prestataire`) génère ou met à jour automatiquement une dépense liée au prestataire pour le suivi de la dette du cabinet.
- **Calcul et Gestion des Délais de Livraison** : Saisie manuelle du délai en jours lors de la création d'une commande pour pré-remplir la date d'estimation de livraison (`date_empreinte + delai_jours`), modifiable manuellement.
- **Carnet de Commandes Globale & Actions par Lot (Bulk Actions)** : Nouvel écran récapitulatif filtrable par prestataire, statut, patient et dates, avec cartes de KPI prestataires et action groupée pour marquer plusieurs commandes comme "Livrée" en un seul clic à la réception des colis.
- **Fiche Patient (Onglet Empreintes & Couronnes)** : Nouvel onglet affichant l'historique des empreintes du patient avec accès direct aux cas 3Shape, statut des essayages et indication du prix prestataire engagé.
- **Composant Réutilisable `ToothSelector`** : Refactoring de `Odontogramme.tsx` en composant générique `ToothSelector` pour la sélection interactive des dents concernées (notation FDI).

## Capabilities

### New Capabilities
- `commandes-empreintes`: Gestion du carnet de commandes d'empreintes/prothèses, des workflows simples et multi-étapes (essayages), des retouches labo, du tableau de bord de ponctualité et statistiques des prestataires, de l'interfaçage 3Shape Communicate via Deep-Link, du rattachement financier aux prestataires et du composant de sélection des dents.

### Modified Capabilities
- `activation-fonctionnalites`: Ajout du drapeau `commandes_empreintes_enabled` dans la configuration des fonctionnalités optionnelles et conditionnement du menu principal et de la fiche patient.

## Impact

- **Backend (Python / FastAPI / SQLite)** :
  - Nouvelles routes API dans `apps/api/crm/` pour les CRUD de `commandes_empreintes`, actions de statut par lot et calculs des statistiques prestataires (`/stats-prestataires`).
  - Nouvelle table SQLite dans `apps/api/crm/db.py` et requêtes d'agrégation dans `repo.py`.
  - Intégration automatique avec la table `depenses`.
- **Frontend (React / Vite / TypeScript)** :
  - Mise à jour de `FonctionnalitesTab.tsx`, `Shell.tsx`, `App.tsx`.
  - Nouveau composant réutilisable `ToothSelector.tsx` (ex-Odontogramme).
  - Nouvelle screen `CommandesEmpreintes.tsx` (Carnet de commandes) avec cartes KPI prestataires, table, filtres, bulk actions, gestion des essayages/retouches et dialogs.
  - Nouvel onglet dans `PatientDetail.tsx`.
