## 1. Modèle de données & Schéma SQLite (Backend)

- [ ] 1.1 Créer la migration SQLite pour les tables `feature_usage_events` et `feature_usage_stats`
- [ ] 1.2 Implémenter les méthodes d'accès aux données (DAO/Service) pour l'enregistrement d'événements et le calcul des agrégats

## 2. API Endpoints & Logique d'Agrégation (Backend FastAPI)

- [ ] 2.1 Implémenter l'endpoint `POST /api/analytics/usage/events` pour la réception d'événements unitaires ou en batch
- [ ] 2.2 Implémenter l'endpoint `GET /api/analytics/usage` avec filtres par période et calcul des scores d'utilisation
- [ ] 2.3 Implémenter les endpoints `POST /api/analytics/usage/pin` (surcharge manuelle) et `POST /api/analytics/usage/reset`
- [ ] 2.4 Ajouter le job de purge automatique des événements de plus de 90 jours lors de l'initialisation du sidecar

## 3. Infrastructure & Services de Télémétrie (Frontend React)

- [ ] 3.1 Créer le service `analyticsService` avec gestion de tampon en mémoire (batching) et envoi asynchrone non-bloquant
- [ ] 3.2 Créer le hook et contexte React `AnalyticsProvider` / `useAnalytics` pour l'enregistrement fluide des actions UI
- [ ] 3.3 Créer le hook `useFeatureUsage` pour permettre aux composants d'interroger la popularité et le statut d'épinglage des fonctionnalités

## 4. Instrumentation des Actions & Fonctionnalités Clés (Frontend & Backend)

- [ ] 4.1 Ajouter la télémétrie d'usage sur la création/édition des notes d'honoraires et règlements
- [ ] 4.2 Ajouter la télémétrie d'usage sur l'envoi de messages et modèles WhatsApp ainsi que l'emailing
- [ ] 4.3 Ajouter la télémétrie d'usage sur la consultation/modification des fiches patients, ordonnances et schémas dentaires
- [ ] 4.4 Ajouter la télémétrie d'usage sur les accès aux modules de dépenses et statistiques cabinet

## 5. Interface Utilisateur & Tableau de Bord d'Analyse (Paramètres)

- [ ] 5.1 Développer l'onglet `FeatureUsageAnalyticsTab` dans les paramétrages du cabinet
- [ ] 5.2 Implémenter la visualisation graphique et sous forme de tableau (Top fonctionnalités, sous-utilisées, niveau d'usage)
- [ ] 5.3 Implémenter l'action d'épinglage / masque manuel d'une fonctionnalité pour la mise en avant dynamique dans l'UI
- [ ] 5.4 Ajouter la fonctionnalité d'export CSV des données d'analyse d'usage

## 6. Tests & Validation

- [ ] 6.1 Rédiger les tests unitaires et d'intégration backend pour la collecte, le scoring et l'agrégation
- [ ] 6.2 Valider le comportement du batching frontend et vérifier l'isolation locale 100% SQLite
