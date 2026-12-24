## 1. Feature Flag & Administration

- [x] 1.1 Ajouter la clé `commandes_empreintes_enabled` dans les réglages des fonctionnalités (`apps/api/crm/repo.py` et `FonctionnalitesTab.tsx`)
- [x] 1.2 Conditionner l'apparition de la route `/commandes-empreintes` et du menu latéral dans `Shell.tsx` et `App.tsx`

## 2. Base de données & Backend (FastAPI / SQLite)

- [x] 2.1 Ajouter la table `commandes_empreintes` (colonnes `type_workflow`, `statut`, `motif_retouche`, `date_renvoi_labo`, `lien_3shape`, index et clés étrangères) dans `apps/api/crm/db.py`
- [x] 2.2 Ajouter les modèles Pydantic et fonctions CRUD pour les workflows simples, complexes (essayages) et retouches dans `apps/api/crm/repo.py`
- [x] 2.3 Connecter la création/modification d'une commande à la création/mise à jour d'une ligne dans `depenses`
- [x] 2.4 Implémenter la logique de calcul des statistiques prestataires (taux de ponctualité, délai moyen réel, taux de retouche) dans `apps/api/crm/repo.py`
- [x] 2.5 Exposer les endpoints API FastAPI (`GET`, `POST`, `PUT`, `DELETE`, `POST /bulk-statut`, et `GET /stats-prestataires`) dans `apps/api/crm/main.py`

## 3. Frontend - Refactoring Composant Dentaire & Hooks API

- [x] 3.1 Refactoriser `Odontogramme.tsx` pour créer le composant réutilisable `ToothSelector.tsx` dans `apps/web/src/components/common/`
- [x] 3.2 Déclarer les types TypeScript et les hooks TanStack Query pour les commandes d'empreintes et statistiques prestataires dans `apps/web/src/hooks/` et `apps/web/src/api/`

## 4. Frontend - Écran Carnet de Commandes (Page Globale) & 3Shape

- [x] 4.1 Créer le composant de cartes KPI prestataires (`LabStatsCards.tsx`) affichant la ponctualité, les délais moyens réels et les retouches
- [x] 4.2 Créer l'écran `CommandesEmpreintes.tsx` avec la barre de filtres (Prestataire, Statut, Patient, Dates)
- [x] 4.3 Implémenter le tableau des commandes avec badges de statut d'essayage/retouche, bouton d'accès direct 3Shape Communicate (`[🔗 Ouvrir 3Shape]`) et actions de transition d'état
- [x] 4.4 Implémenter la fonctionnalité d'action par lot (Bulk Action) pour cocher plusieurs commandes et les marquer comme "Livrée" en un clic
- [x] 4.5 Implémenter la boîte de dialogue de création/édition de commande (choix du type de workflow simple/complexe, saisie 3Shape, calcul automatique de la date d'estimation et `ToothSelector`)
- [x] 4.6 Implémenter la boîte de dialogue de signalement de retouche/réfection labo (`RetoucheDialog.tsx`)

## 5. Frontend - Onglet Fiche Patient & Tests

- [x] 5.1 Ajouter l'onglet "Empreintes & Couronnes" dans `PatientDetail.tsx` listant l'historique prothétique (étapes d'essayage, retouches, prix prestataire et lien 3Shape)
- [x] 5.2 Réaliser la vérification globale (linting, tests unitaires et validation manuelle du flux)
