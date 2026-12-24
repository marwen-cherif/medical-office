## ADDED Requirements

### Requirement: Infrastructure d'internationalisation et chargement des traductions
The system SHALL provide a centralized i18n framework supporting structured dictionaries (JSON files), namespace-based key resolution, and typed translation functions in the React frontend.

#### Scenario: Initialisation de la langue par défaut
- **WHEN** l'application CRM est démarrée sans préférence enregistrée
- **THEN** la langue d'affichage active MUST être le français (`fr`) et les libellés traduits MUST provenir des dictionnaires de ressources français.

#### Scenario: Résolution d'une clé de traduction typée
- **WHEN** un composant React invoque le hook `useTranslation()` avec une clé valide (ex: `t('common.actions.save')`)
- **THEN** le système SHALL retourner le texte correspondant dans la langue actuellement active.

#### Scenario: Repli automatique sur la langue par défaut (Fallback)
- **WHEN** une clé de traduction est demandée dans une langue secondaire mais est absente de son dictionnaire
- **THEN** le système SHALL afficher la chaîne de traduction équivalente du dictionnaire français par défaut.

### Requirement: Sélecteur de langue et persistance de la préférence utilisateur
The system SHALL allow users to switch the active display language dynamically and MUST persist the selected language preference in local storage.

#### Scenario: Changement dynamique de langue
- **WHEN** l'utilisateur choisit une nouvelle langue via le composant sélecteur de langue (`LanguageSelector`)
- **THEN** l'interface utilisateur SHALL se ré-afficher immédiatement dans la langue sélectionnée sans rechargement de page.

#### Scenario: Persistance et restauration de la préférence linguistique
- **WHEN** l'utilisateur redémarre l'application CRM après avoir modifié la langue
- **THEN** le système SHALL lire et appliquer automatiquement la langue enregistrée dans le stockage local (`localStorage`).

### Requirement: Formatage localisé des dates, monnaies et nombres
The system SHALL format dates, currency values, and numeric quantities according to the formatting conventions of the active language locale.

#### Scenario: Formatage monétaire selon la locale
- **WHEN** un montant de note d'honoraires est affiché avec la locale française (`fr`)
- **THEN** le système SHALL appliquer le formatage monétaire français (ex: `1 250,00 €`).

#### Scenario: Formatage de date localisée
- **WHEN** une date de rendez-vous ou d'acte médical est affichée sous la locale anglaise (`en`)
- **THEN** le système SHALL formater la date conformément aux règles de la locale anglaise.

### Requirement: Validation automatique de non-régression et parité des clés
The test suite SHALL validate key parity across languages and MUST ensure component tests execute with full French translation resolution.

#### Scenario: Non-régression des tests d'affichage de composants
- **WHEN** un composant migré vers i18n est rendu dans les tests Vitest via `renderWithProviders`
- **THEN** les textes français traduits MUST être rendus à 100% à l'identique pour valider les assertions existantes.

#### Scenario: Détection automatique d'absence de parité entre langues
- **WHEN** le test de parité des clés `i18n-parity.spec.ts` est exécuté
- **THEN** le test MUST échouer si une clé présente dans la langue française par défaut manque dans une langue secondaire.
