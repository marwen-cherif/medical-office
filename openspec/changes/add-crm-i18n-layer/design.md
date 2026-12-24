## Context

Le CRM du cabinet médical utilise actuellement du texte statique rédigé en dur en français dans les composants React de l'application frontend Vite (`apps/web`). Afin de faciliter le support multilingue et de préparer l'ouverture à de nouvelles langues (ex: anglais, espagnol, arabe), nous introduisons une couche d'internationalisation (i18n) modulaire et typée.

## Goals / Non-Goals

**Goals:**
- Proposer une infrastructure i18n intégrée à React (`i18next` + `react-i18next`) avec typage strict TypeScript des clés de traduction.
- Découpler les textes de l'interface utilisateur grâce à des dictionnaires JSON organisés par domaines fonctionnels (namespaces : `common`, `patients`, `appointments`, `billing`, `settings`).
- Mettre en place un tooling d'extraction automatique (`i18next-parser`) pour détecter les chaînes à traduire et maintenir à jour les dictionnaires sans oubli.
- Garantir une **migration sans régression** sur l'ensemble de l'application via des tests automatisés Vitest enrichis du dictionnaire `fr` et des contrôles de parité de clés.
- Persister le choix de langue de l'utilisateur dans `localStorage` avec détection de la langue du navigateur et repli (fallback) automatique vers le français (`fr`).
- Fournir un composant UI `LanguageSelector` permettant de basculer la langue d'affichage dynamiquement sans rechargement de page.
- Supporter le formatage localisé des dates (via `Intl.DateTimeFormat` / `date-fns`), devises (`Intl.NumberFormat`) et nombres.

**Non-Goals:**
- Traduction automatique dynamique à la volée des saisies médicales des praticiens (les données patient restent enregistrées dans la langue de saisie).
- Internationalisation de la base SQLite et du sidecar Python FastAPI (la couche i18n est limitée à la couche d'affichage frontend React).

## Decisions

### 1. Choix de `i18next` / `react-i18next` vs Alternatives

- **Raisonnement** : `react-i18next` est la solution standard industrielle la plus mature et complète pour React avec Vite/TypeScript. Elle offre un typage natif TypeScript via déclaration de module, la séparation par namespaces, l'interpolation de variables (`{{count}}`), les pluriels et un écosystème d'outils d'extraction automatique d'excellente qualité.
- **Alternatives examinées & comparées** :
  - *FormatJS / react-intl* : Basé sur la syntaxe ICU MessageFormat. Très verbeux en code (`<FormattedMessage id="..." />`), intégration TypeScript moins fluide, dépendance forte à des compilateurs spécifiques.
  - *LinguiJS* : Utilise la compilation de macros JS/TS (`t\`Hello ${name}\``). Exige une configuration de plugin Babel/Vite complexe et introduit de la magie à la compilation qui complique le débogage avec Vite/Vitest.
  - *typesafe-i18n* : Génère du code TypeScript strict pour chaque clé. Très performant mais l'outillage d'extraction automatique est moins flexible que l'écosystème i18next et moins standard.
  - *Solution custom (React Context)* : Système fait maison avec un simple objet JS. Inconvénients majeurs : manque de gestion des pluriels, pas d'interpolation complexe, aucun tooling d'extraction automatique, risque de bugs lors de la montée en charge.

### 2. Stratégie de Maintenance et d'Extraction Automatique (`i18next-parser`)

- **Raisonnement** : Pour maintenir proprement les traductions au fil de l'évolution du code sans oublier de libellés :
  1. **Extraction par CLI** : Intégration de `i18next-parser` lancé via le script `pnpm i18n:extract` (ou `npm run i18n:extract`). Il analyse les fichiers `.tsx` et `.ts` dans `src/`, repère toutes les occurrences de `t('namespace.key')` ou `<Trans i18nKey="..." />`, et synchronise automatiquement les fichiers JSON (`locales/fr/*.json`, `locales/en/*.json`).
  2. **Détection des clés manquantes / obsolètes** : `i18next-parser` préserve les traductions existantes, insère les nouvelles clés manquantes (avec valeur par défaut) et peut alerter sur les clés supprimées du code.
  3. **Vérification TypeScript statique** : Grâce au typage de `i18next.d.ts` lié à `fr/common.json`, toute utilisation d'une clé inexistante dans le code provoque une erreur de compilation lors de `pnpm typecheck`.

### 3. Stratégie Anti-Régression pour la Migration

- **Garantie 1 : Protection des tests automatisés Vitest**
  - Mettre à jour `renderWithProviders` dans `apps/web/src/test/test-utils.tsx` pour initialiser `i18next` avec les vraies traductions `fr.json` pendant l'exécution des tests (`lng: 'fr'`, `initImmediate: false`).
  - Ainsi, les assertions de tests existantes basées sur le texte français (ex: `screen.getByText("Ajouter un patient")`) continuent de passer à 100% sans aucun échec de régression.

- **Garantie 2 : Valeurs de secours inline (Inline Fallbacks)**
  - Lors du remplacement des chaînes en dur, spécifier systématiquement la valeur française par défaut dans l'appel `t()` : `t('patients.title', 'Liste des patients')`.
  - Si une clé manque dans les dictionnaires en environnement de production, l'application restitue le texte français de secours au lieu d'afficher une clé brute (ex: `patients.title`).

- **Garantie 3 : Test automatisé de parité et complétude des clés JSON**
  - Ajouter un test Vitest `src/i18n/__tests__/i18n-parity.spec.ts` qui compare les fichiers JSON de toutes les langues.
  - Le test valide que :
    1. Toutes les clés définies dans `fr/*.json` existent également dans `en/*.json`.
    2. Aucune clé n'est vide (`""`).
    3. Les paramètres d'interpolation (ex: `{{count}}`, `{{name}}`) correspondent exactement dans toutes les langues.

- **Garantie 4 : Migration progressive par modules métier**
  - Migrer écran par écran (Navigation → Patients → Billing → Appointments).
  - Après la migration de chaque module, exécuter `pnpm test` et `pnpm typecheck` pour valider l'absence de régression avant de passer au module suivant.

### 4. Organisation par Namespaces et Dictionnaires

- **Raisonnement** : Structurer les traductions dans `apps/web/src/i18n/locales/{lang}/{namespace}.json` (`common.json`, `patients.json`, `billing.json`, `appointments.json`, `settings.json`).
- **Typage TypeScript** : Utiliser la déclaration de module `i18next.d.ts` basée sur le dictionnaire français par défaut pour bénéficier de l'autocomplétion et de la détection d'erreurs de clés à la compilation TypeScript.

### 5. Gestion du Formatage Localisé

- **Raisonnement** : Utiliser les APIs natives `Intl.DateTimeFormat` et `Intl.NumberFormat` couplées aux utilitaires `date-fns/locale` pour garantir une mise en forme conforme aux conventions régionales de la langue sélectionnée (ex: format de date `DD/MM/YYYY` en FR vs `MM/DD/YYYY` en EN, format monétaire `1 250,00 €` vs `$1,250.00`).

## Risks / Trade-offs

- **[Clés manquantes dans une nouvelle langue]** → Configuration du fallback automatique vers la langue par défaut (`fr`) et affichage d'un avertissement en environnement de développement si une clé manque.
- **[Refactorisation progressive importante des composants]** → Migration par étapes : prioriser la navigation, les en-têtes et les modules principaux (`patients`, `billing`) sans casser la compatibilité des composants existants.
- **[Support RTL (Right-To-Left) futur pour l'arabe]** → Prévoir l'attribut HTML `dir="ltr|rtl"` géré dynamiquement sur le document root lors du changement de langue.

## Migration Plan

1. Installation de `i18next`, `react-i18next` et `i18next-parser` dans `apps/web`.
2. Création de l'arborescence `src/i18n/` avec la configuration i18n, la déclaration de types et les dictionnaires de base (`fr` et `en`).
3. Ajout de la configuration `i18next-parser.config.ts` et du script `pnpm i18n:extract` dans `apps/web/package.json`.
4. Encapsulation de l'application React avec le provider i18n et intégration dans `renderWithProviders` pour les tests Vitest.
5. Création du test de parité des clés JSON (`src/i18n/__tests__/i18n-parity.spec.ts`).
6. Intégration du composant `LanguageSelector` dans les réglages et l'en-tête principal.
7. Remplacement des libellés en dur par `useTranslation()` dans les composants et écrans CRM et exécution régulière de `pnpm i18n:extract` et `pnpm test`.
