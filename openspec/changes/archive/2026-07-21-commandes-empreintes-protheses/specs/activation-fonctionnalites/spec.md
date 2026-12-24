# activation-fonctionnalites

## ADDED Requirements

### Requirement: Contrôle d'activation du module Commandes d'Empreintes
Le système SHALL intégrer une option `commandes_empreintes_enabled` (par défaut `false`) dans les réglages des fonctionnalités optionnelles (`/api/settings/features`). Lorsque ce drapeau est activé, le système SHALL afficher l'entrée "Carnet de Commandes" dans la navigation latérale principale et l'onglet "Empreintes & Couronnes" sur les fiches patients.

#### Scenario: Affichage du menu et de l'onglet patient lorsque la fonctionnalité est activée
- **WHEN** le drapeau `commandes_empreintes_enabled` est activé dans l'onglet Paramétrage > Fonctionnalités
- **THEN** l'entrée de navigation "Carnet de Commandes" apparaît dans le menu latéral (route `/commandes-empreintes`) et l'onglet "Empreintes & Couronnes" est disponible sur la fiche des patients.

#### Scenario: Masquage lorsque la fonctionnalité est désactivée
- **WHEN** le drapeau `commandes_empreintes_enabled` est désactivé
- **THEN** l'entrée de navigation "Carnet de Commandes" et l'onglet patient "Empreintes & Couronnes" sont masqués de l'interface utilisateur.
