## 1. Configuration et infrastructure i18n

- [ ] 1.1 Installer les dépendances `i18next` et `react-i18next` dans le projet `apps/web`
- [ ] 1.2 Créer le module de configuration `apps/web/src/i18n/index.ts` avec la détection de la langue, le fallback `fr` et la persistance dans `localStorage`
- [ ] 1.3 Configurer les types TypeScript dans `apps/web/src/i18n/i18next.d.ts` pour offrir le typage strict et l'autocomplétion des clés de traduction
- [ ] 1.4 Créer les dictionnaires de traduction initiaux organisés par namespaces (`common`, `patients`, `billing`, `appointments`, `settings`) pour les langues `fr` et `en`
- [ ] 1.5 Configurer `i18next-parser` (`i18next-parser.config.ts`) et le script `pnpm i18n:extract` pour l'extraction automatique des clés du code source `.tsx`

## 2. Composants UI et Utilitaires

- [ ] 2.1 Développer le composant `LanguageSelector` dans `apps/web/src/components/common/LanguageSelector.tsx`
- [ ] 2.2 Créer les fonctions utilitaires de formatage localisé des dates, monnaies et nombres basées sur les API `Intl` dans `apps/web/src/lib/formatters.ts`
- [ ] 2.3 Intégrer le sélecteur de langue dans la barre d'en-tête / paramètres de l'interface CRM

## 3. Refactorisation des modules CRM

- [ ] 3.1 Refactoriser l'en-tête, le menu principal et les boutons d'action génériques avec les clés `common`
- [ ] 3.2 Remplacer les libellés statiques du module des Fiches Patients par le hook `useTranslation('patients')`
- [ ] 3.3 Remplacer les libellés statiques des Notes d'Honoraires et Dépenses par le hook `useTranslation('billing')`
- [ ] 3.4 Remplacer les libellés statiques du module de Rendez-vous et de l'Agenda par le hook `useTranslation('appointments')`

## 4. Tests et Validation

- [ ] 4.1 Mettre à jour la configuration de test Vitest dans `apps/web/src/test/` pour englober les composants sous le provider i18n
- [ ] 4.2 Écrire les tests unitaires pour le composant `LanguageSelector` et les utilitaires de formatage localisé
- [ ] 4.3 Développer le test automatisé de parité des clés JSON `apps/web/src/i18n/__tests__/i18n-parity.spec.ts`
- [ ] 4.4 Valider la compilation TypeScript (`npm run typecheck`) et la réussite des tests (`npm test`)
