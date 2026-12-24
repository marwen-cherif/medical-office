## Why

Actuellement, l'ensemble de l'interface utilisateur du CRM (textes, libellés, messages d'erreur, formats de dates et nombres) est écrit en dur en français dans les composants React. Il est nécessaire d'introduire une couche d'abstraction architecturale pour l'internationalisation (i18n) afin de découpler la logique d'affichage des chaînes de caractères, de faciliter la traduction et de permettre l'ajout ultérieur de nouvelles langues (ex: anglais, espagnol, arabe) sans refactoriser le code source des composants UI.

## What Changes

- Introduction d'une infrastructure d'internationalisation (i18n) légère et fortement typée dans l'application frontend React (`apps/web`).
- Extraction des chaînes de caractères codées en dur vers des dictionnaires de traduction structurés par domaine/module (fichiers JSON ou dictionnaire TypeScript).
- Création d'un provider i18n et d'un hook React `useTranslation` (ou intégration `i18next`/`react-i18next`) offrant l'interpolation dynamique de variables, le pluralisme et le typage strict des clés de traduction.
- Ajout d'un composant sélecteur de langue dans les paramètres/en-tête de l'application et persistance automatique du choix dans le stockage local (`localStorage`).
- Formatage localisé des dates, monnaies et nombres selon la locale active via la plateforme standard `Intl`.

## Capabilities

### New Capabilities
- `crm-i18n-framework`: Infrastructure d'internationalisation du CRM permettant la traduction dynamique de l'interface, la gestion centralisée des dictionnaires de langues et la persistance des préférences linguistiques de l'utilisateur.

### Modified Capabilities

## Impact

- Frontend React (`apps/web`) : Création du module `src/i18n/` (dictionnaires, provider, hooks, utilitaires de détection/formatage).
- Composants UI & Écrans (`apps/web/src/components/`, `apps/web/src/screens/`) : Refactorisation pour utiliser le hook de traduction au lieu de libellés statiques.
- Tests unitaires (`apps/web/src/test/`) : Intégration du provider i18n dans le wrapper de rendu de test (`renderWithProviders`).
