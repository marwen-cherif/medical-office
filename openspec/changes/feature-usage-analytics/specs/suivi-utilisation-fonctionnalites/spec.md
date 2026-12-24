# suivi-utilisation-fonctionnalites

## ADDED Requirements

### Requirement: Enregistrement et Télémétrie Fine des Événements d'Utilisation

Le système SHALL capturer les événements d'utilisation des fonctionnalités et actions utilisateur (clic sur un bouton, ouverture de module, génération de document, action sur fiche patient) avec un identifiant de fonctionnalité (`feature_key`), une catégorie (`category`), un nom d'action (`action_name`) et des métadonnées optionnelles. Côté frontend, les événements SHALL être mis en file d'attente et transmis en tâche de fond (batching) vers le backend afin de garantir zéro impact sur la réactivité de l'application.

#### Scenario: Interception d'une action utilisateur et mise en batch

- **WHEN** un utilisateur effectue une action suivie (ex. validation d'une note d'honoraires ou clic sur l'envoi WhatsApp)
- **THEN** le système enregistre l'événement localement en mémoire et l'envoie en tâche de fond au backend sans bloquer l'interface

#### Scenario: Enregistrement d'événements backend directs

- **WHEN** une action métier critique est exécutée directement côté API (ex. génération de document PDF ou calcul de décompte)
- **THEN** le backend enregistre directement l'événement d'utilisation associé dans le journal de télémétrie

### Requirement: Agrégation et Stockage Local des Métriques

Le système SHALL stocker l'intégralité des métriques de télémétrie dans la base de données locale SQLite (`feature_usage_events` et `feature_usage_stats`). Le système SHALL agréger périodiquement ou à la volée le compteur total d'utilisations, l'utilisation sur 7 jours, l'utilisation sur 30 jours, la date de dernière utilisation ainsi qu'un score d'utilisation pondéré pour chaque fonctionnalité.

#### Scenario: Calcul du score et agrégation d'utilisation

- **WHEN** de nouveaux événements d'utilisation sont enregistrés pour une fonctionnalité donnée
- **THEN** le système met à jour la table d'agrégation `feature_usage_stats` en re-calculant le compteur total, la date de dernière utilisation et le score de fréquence

#### Scenario: Respect de la confidentialité et stockage local

- **WHEN** la télémétrie d'utilisation est enregistrée et agrégée
- **THEN** toutes les données restent exclusivement stockées en local sur la base SQLite du cabinet sans aucun envoi vers un serveur externe

### Requirement: Endpoints API de Restitution des Statistiques d'Utilisation

Le système SHALL exposer un groupe d'endpoints API sous `/api/analytics/usage` permettant de récupérer le classement global des fonctionnalités par fréquence d'utilisation, le filtrage par période (7 jours, 30 jours, tout l'historique), ainsi que les recommandations de mise en avant (fonctions les plus sollicitées vs fonctions sous-utilisées).

#### Scenario: Consultation des statistiques d'utilisation globales

- **WHEN** l'interface client demande la liste des statistiques d'utilisation via `GET /api/analytics/usage`
- **THEN** le système retourne la liste structurée des fonctionnalités ordonnée par score d'utilisation, avec le détail du nombre d'exécutions et le niveau d'usage (Fort, Moyen, Faible)

#### Scenario: Réinitialisation ou purge des statistiques

- **WHEN** un utilisateur administrateur demande la réinitialisation de l'historique de télémétrie via `POST /api/analytics/usage/reset`
- **THEN** le système réinitialise les compteurs d'utilisation et journalise l'opération de réinitialisation

### Requirement: Tableau de Bord d'Analyse et Gestion de Mise en Avant dans l'UI

Le système SHALL fournir un onglet « Analyse d'utilisation » dans l'espace de paramétrage permettant de visualiser graphiquement le niveau d'adoption des différentes fonctionnalités. Cet écran SHALL permettre également à l'utilisateur de forcer la mise en avant (épinglage / « Toujours mettre en avant ») ou le masquage d'une fonctionnalité dans la navigation rapide.

#### Scenario: Consultation du tableau de bord d'analyse

- **WHEN** l'utilisateur accède à l'onglet « Analyse d'utilisation » des paramètres
- **THEN** le système affiche les graphiques et cartes d'utilisation triés par fréquence d'usage, accompagnés d'indicateurs visuels recommandant l'accentuation des fonctions clés

#### Scenario: Surcharge manuelle de mise en avant d'une fonctionnalité

- **WHEN** l'utilisateur active l'option « Épingler dans les accès rapides » pour une fonctionnalité peu utilisée mais essentielle
- **THEN** le système enregistre cette préférence et force son affichage prioritaire indépendamment de son score d'usage automatisé

### Requirement: Adaptabilité Dynamique des Composants Interface (Hook & Indications)

Le système SHALL exposer un hook React frontend `useFeatureUsage` et des utilitaires d'UI permettant aux menus, barre d'actions rapides et tableaux de bord d'adapter dynamiquement l'affichage (ex. afficher un badge « Populaire », positionner en haut de liste ou suggérer un raccourci) selon l'usage constaté ou les règles d'épinglage.

#### Scenario: Détection dynamique d'une fonctionnalité très sollicitée

- **WHEN** un composant UI consulte `useFeatureUsage('note_honoraires')` et que la fonctionnalité possède un score d'usage élevé
- **THEN** le hook indique que la fonctionnalité est candidate à la mise en avant prioritaire (raccourci clavier, positionnement en tête de menu)
