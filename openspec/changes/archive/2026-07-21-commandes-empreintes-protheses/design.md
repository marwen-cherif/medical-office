## Context

Le cabinet médical s'appuie sur une application de bureau Tauri / Web avec un frontend React (Vite / Tailwind / Shadcn UI) et un backend FastAPI / SQLite (`apps/api/crm/`). Le système dispose déjà des modules `patients`, `prestataires` et `depenses`.

Le médecin utilise un scanner optique 3Shape pour acquérir les empreintes 3D des patients. Les cas 3Shape sont hébergés sur la plateforme 3Shape Communicate et accessibles par URL / Deep-Link depuis son smartphone ou navigateur Web.

L'objectif de cette conception est d'introduire le module de gestion des commandes d'empreintes et prothèses dentaires de façon modulaire, incluant les workflows complexes (essayages d'armature/biscuit), la gestion des retouches labo, le calcul des statistiques de ponctualité des laboratoires, l'interfaçage 3Shape par lien profond, le suivi financier des engagements prothétiques, le calcul de date d'estimation et la gestion de réception par lot.

## Goals / Non-Goals

**Goals:**
- Proposer un schéma de base de données relationnel SQLite propre pour `commandes_empreintes` (avec colonnes de workflow `type_workflow`, `statut`, `motif_retouche`, `date_renvoi_labo`, `lien_3shape`) lié à `patients`, `prestataires` et `depenses`.
- Offrir la gestion des workflows simples et complexes (essayage armature / biscuit) ainsi que le cycle de retouche/réfection.
- Proposer l'endpoint API `/api/commandes-empreintes/stats-prestataires` calculant la ponctualité (%), le délai moyen réel et le taux de retouche des prothésistes.
- Offrir un accès direct au dossier 3Shape Communicate (Web/Mobile App) depuis les lignes de commande du Carnet et de la Fiche Patient.
- Créer un backend FastAPI robuste exposant les endpoints CRUD et un endpoint d'action par lot (`/api/commandes-empreintes/bulk-statut`).
- Intégrer automatiquement la création de dépense lors de la saisie d'un prix prestataire.
- Refactoriser l'Odontogramme existant en un composant UI réutilisable `ToothSelector.tsx`.
- Fournir l'écran complet "Carnet de Commandes" avec cartes KPI prestataires, filtres, boutons 3Shape et bulk actions.
- Fournir le nouvel onglet "Empreintes & Couronnes" dans la fiche patient.
- Gérer l'activation par le Feature Flag `commandes_empreintes_enabled`.

**Non-Goals:**
- Exportation Excel (.xlsx) de la vue filtrée (réservé à une itération dédiée).
- Interfaçage direct par clé d'API OAuth2 3Shape Communicate (réservé à une itération ultérieure).
- Calcul automatique d'un délai par défaut spécifique à chaque prestataire (délai saisi manuellement pour l'instant).
- Module d'alertes basées sur les rendez-vous d'agenda (module agenda non existant à ce stade).

## Decisions

### 1. Structure de la table SQLite `commandes_empreintes`
- **Décision** : Créer la table avec les colonnes suivantes :
  ```sql
  CREATE TABLE IF NOT EXISTS commandes_empreintes (
      id                             INTEGER PRIMARY KEY AUTOINCREMENT,
      patient_id                     INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
      prestataire_id                 INTEGER NOT NULL REFERENCES prestataires(id) ON DELETE RESTRICT,
      depense_id                     INTEGER REFERENCES depenses(id) ON DELETE SET NULL,
      type_workflow                  TEXT NOT NULL DEFAULT 'simple', -- 'simple' | 'complexe'
      statut                         TEXT NOT NULL DEFAULT 'commandee', -- 'commandee' | 'essayage_armature' | 'essayage_biscuit' | 'livree' | 'en_retouche' | 'posee' | 'annulee'
      date_empreinte                 TEXT NOT NULL,
      delai_jours                    INTEGER NOT NULL DEFAULT 7,
      date_livraison_estimee         TEXT NOT NULL,
      date_livraison_reelle          TEXT,
      date_pose                      TEXT,
      motif_retouche                 TEXT,
      date_renvoi_labo               TEXT,
      nature_travail                 TEXT NOT NULL,
      marque_implant                 TEXT,
      materiau                       TEXT,
      teinte                         TEXT,
      dents                          TEXT,
      prix_prestataire               REAL NOT NULL DEFAULT 0,
      lien_3shape                    TEXT,
      notes                          TEXT,
      created_at                     TEXT NOT NULL DEFAULT (datetime('now')),
      updated_at                     TEXT NOT NULL DEFAULT (datetime('now'))
  );
  ```

### 2. Algorithme des Statistiques & Ponctualité Prestataires (`/stats-prestataires`)
- **Décision** : Calculer côté backend SQL :
  - `taux_ponctualite` : $100 \times \frac{\text{Count(date\_livraison\_reelle} \le \text{date\_livraison\_estimee)}}{\text{Count(date\_livraison\_reelle IS NOT NULL)}}$
  - `delai_moyen_reel` : Moyenne de `julianday(date_livraison_reelle) - julianday(date_empreinte)`
  - `taux_retouche` : $100 \times \frac{\text{Count(motif\_retouche IS NOT NULL)}}{\text{Total commandes}}$

### 3. Interfaçage 3Shape Communicate via Lien Profond (Mode 1)
- **Décision** : Utiliser la colonne `lien_3shape TEXT`. L'interface React affiche un bouton d'action **`[🔗 Ouvrir 3Shape]`** lorsque cette URL est renseignée.

### 4. Schéma SQLite & Relation avec la table `depenses`
- **Décision** : Chaque fois qu'une commande d'empreinte est créée avec un `prix_prestataire > 0`, le service backend insère automatiquement une ligne dans `depenses` avec le motif `"Prothèse / Empreinte - [nature_travail] (Patient: [nom_patient])"`, liant la dette au prestataire.

### 5. Refactoring de `Odontogramme.tsx` vers `ToothSelector.tsx`
- **Décision** : Déplacer le composant de sélection interactive de dents vers `@/components/common/ToothSelector.tsx` avec une API uniforme (`value: string[]`, `onChange: (dents: string[]) => void`, `readOnly?: boolean`).

## Risks / Trade-offs

- **[Risque] Transitions de statut invalides** → **Atténuation** : Validation des transitions selon le `type_workflow` dans le service backend.
- **[Risque] URL 3Shape mal saisie par l'utilisateur** → **Atténuation** : Validation de format URL dans le composant formulaire React (`http://` ou `https://` obligatoire).

## Migration Plan

1. Exécuter la migration SQLite additive dans `apps/api/crm/db.py` pour créer la table `commandes_empreintes`.
2. Déployer les endpoints backend `apps/api/crm/` (`/api/commandes-empreintes` et `/stats-prestataires`).
3. Déployer les composants React frontend (`ToothSelector.tsx`, `CommandesEmpreintes.tsx`, `LabStatsCards.tsx`, `FonctionnalitesTab.tsx`, `Shell.tsx`, `PatientDetail.tsx`).
