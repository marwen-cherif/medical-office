## Why

Afin d'optimiser l'expérience utilisateur et de décider quelles fonctionnalités doivent être mises en avant (ou simplifiées/masquées), le système a besoin d'un mécanisme global de mesure fine de l'utilisation des actions et fonctionnalités (télémétrie / analytique d'usage). Actuellement, il n'existe aucun suivi centralisé permettant de savoir quels boutons, formulaires ou modules sont fréquemment ou rarement utilisés par les praticiens et secrétaires.

## What Changes

- **Système centralisé de télémétrie d'usage** : Création d'un service d'interception et de comptabilisation des actions utilisateurs (frontend & backend) de manière fine et anonymisée.
- **Stockage et Agrégation SQLite** : Ajout de tables de métriques d'usage (`feature_usage_events`, `feature_usage_stats`) enregistrant la fréquence d'accès, la date de dernière utilisation et le contexte d'action par fonctionnalité/action.
- **API d'Analytics d'utilisation** : Endpoints backend pour collecter les événements en batch/unitaire et restituer les statistiques d'utilisation (top fonctionnalités, fonctionnalités sous-utilisées).
- **Interface de visualisation (Tableau de bord d'Analyse d'Usage)** : Ajout d'un écran/onglet d'administration dans les paramétrages affichant le classement des fonctionnalités avec indicateurs visuels (très utilisée, peu utilisée, recommandée à mettre en avant).
- **Service d'orientation de l'UI (Recommandations d'évidence)** : Fourniture d'un hook/API frontend (`useFeatureUsage`) permettant aux composants UI d'adapter dynamiquement la mise en avant des fonctionnalités selon les habitudes réelles d'utilisation.

## Capabilities

### New Capabilities
- `suivi-utilisation-fonctionnalites`: Collecte fine, agrégation et restitution analytique de l'utilisation des fonctionnalités et actions de l'application pour guider la mise en avant dans l'UI.

### Modified Capabilities
- `<none>`

## Impact

- **Backend FastAPI / Base SQLite** : Nouvelles tables d'agrégation d'événements et endpoints API dans `/api/analytics/usage`.
- **Frontend React** : Hook d'interception globale des évènements utilisateur, utilitaires d'émission de télémétrie (`trackFeatureAction`), et nouvel onglet « Analyse d'utilisation » dans le module de paramétrage.
- **Performance & Confidentialité** : Traitement asymptotique (en tâche de fond / batching côté frontend) pour n'impacter ni la fluidité de l'interface ni la réactivité des requêtes, en garantissant un stockage 100% local (respect de la confidentialité médicale).
