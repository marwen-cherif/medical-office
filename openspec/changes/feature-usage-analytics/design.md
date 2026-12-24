## Context

L'application médicale (desktop Tauri & web) repose sur un monorepo avec un frontend React (Vite) et un sidecar Python FastAPI communiquant avec une base de données locale SQLite. 

Pour aider le praticien et l'équipe du cabinet à identifier les fonctionnalités les plus précieuses et ajuster la mise en avant de l'interface utilisateur (raccourcis, menus prioritaires, suggestions), il est nécessaire de mesurer avec précision l'utilisation réelle des actions et modules sans impacter les performances ni compromettre la confidentialité des données de santé.

## Goals / Non-Goals

**Goals:**
- **Capture non-bloquante et fine** : Mesurer l'accès aux modules, les clics sur les actions clés (création de note d'honoraires, impression, envoi WhatsApp, exports, saisie de règlement) et les appels backend stratégiques.
- **Respect absolu du secret médical et de la vie privée** : Stockage 100% en local dans SQLite. Aucune donnée personnelle patient ni aucune télémétrie n'est envoyée vers des serveurs externes.
- **Moteur d'agrégation & Score d'usage** : Calcul automatique d'un score de récurrence (7 jours, 30 jours, total) pour déterminer quelles fonctionnalités sont très sollicitées, modérées ou sous-utilisées.
- **Interface d'administration & Contrôle manuel** : Tableau de bord visuel dans les paramètres pour consulter les métriques et définir des surcharges (« Toujours épingler » / « Masquer du menu rapide »).
- **Adaptabilité UI** : Fournir un hook React `useFeatureUsage` et des utilitaires d'accès rapide réactifs aux scores calculés.

**Non-Goals:**
- Pas d'intégration d'outils analytiques cloud tiers (Google Analytics, Mixpanel, Amplitude, etc.).
- Pas de profilage comportemental individuel des utilisateurs (uniquement télémétrie agrégée du cabinet).

## Decisions

### 1. Modèle de données SQLite (Événements bruts + Table de synthèse d'agrégation)
- **Modèle choisi** :
  - `feature_usage_events` : id, feature_key, category, action_name, metadata_json, created_at. Rétention glissante automatique (purge des événements de plus de 90 jours).
  - `feature_usage_stats` : feature_key (PK), category, total_count, count_last_7d, count_last_30d, last_used_at, usage_score, is_pinned (boolean), is_hidden (boolean), updated_at.
- **Raison** : Permet à la fois d'avoir une vision chronologique et d'offrir des lectures instantanées à très haute performance pour l'UI via la table de synthèse `feature_usage_stats`.

### 2. Envoi en Batching côté Frontend (`AnalyticsProvider` & Buffer en mémoire)
- **Choix technique** : Un service React `analyticsService` accumule les événements d'action utilisateur dans un tampon en mémoire. Un flush automatique est déclenché toutes les 5 secondes ou lors du déchargement de la page (`visibilitychange` / `beforeunload`).
- **Raison** : Évite de surcharger l'API FastAPI avec une multitude de petites requêtes HTTP à chaque clic ou interaction UI.

### 3. Calcul du Score d'Utilisation Pondéré
- **Formule de scoring** :
  $$\text{usage\_score} = (\text{count\_last\_7d} \times 3) + (\text{count\_last\_30d} \times 1) + \min(\text{total\_count} \times 0.1, 20)$$
- **Raison** : La pondération donne la priorité aux habitudes récentes (7j et 30j) tout en conservant une mémoire des fonctionnalités historiques importantes du cabinet.

### 4. Hook React `useFeatureUsage` et Intégration UI
- **Choix technique** : Le hook expose l'état de mise en avant d'une fonctionnalité (`isHighlighted`, `usageLevel`: 'HIGH' | 'MEDIUM' | 'LOW', `isPinned`).
- **Raison** : Permet aux composants de navigation, menus déroulants et barres d'outils d'adapter leur rendu (badges « Populaire », tri prioritaire) de manière propre et réutilisable.

## Risks / Trade-offs

- **[Risque] Accumulation importante de lignes dans la table des événements** 
  → *Atténuation* : Purge automatique asynchrone des événements de plus de 90 jours lors de l'initialisation du sidecar backend.
- **[Risque] Impact potentiel d'I/O lors de l'écriture en base SQLite** 
  → *Atténuation* : Insertion par paquets dans FastAPI en utilisant des requêtes SQLite optimisées et une transaction unique par batch.

## Migration Plan

1. **Base de données** : Exécuter la migration SQLite pour créer les tables `feature_usage_events` et `feature_usage_stats`.
2. **Backend FastAPI** : Déployer le module `app/routers/analytics.py` et les services associés d'enregistrement et d'agrégation.
3. **Frontend React** : Englober l'application dans `AnalyticsProvider`, intégrer la télémétrie sur les actions clés et ajouter l'onglet « Analyse d'utilisation » dans les paramètres.

## Open Questions

- Souhaite-t-on proposer un export CSV des statistiques d'utilisation depuis l'écran de paramétrage ? *(Oui, sera inclus en option dans le tableau de bord)*.
