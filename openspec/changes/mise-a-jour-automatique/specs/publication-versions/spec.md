# Spec Delta

## Purpose

Produire de façon reproductible, à partir de la branche `main`, une version signée de l'application que les postes installés peuvent recevoir, sans exposer de secret et avec une validation humaine avant diffusion.

## ADDED Requirements

### Requirement: Production déclenchée par une nouvelle version sur `main`

L'arrivée sur `main` d'une version de l'application qui n'a pas encore de release
SHALL déclencher sa production automatique sur une machine neuve, sans dépendre du
poste du développeur. Un autre événement SHALL NOT produire de release.

#### Scenario: Nouvelle version fusionnée

- **WHEN** `main` reçoit la version `1.4.6`, qui n'a pas de release
- **THEN** l'installeur, sa signature et les informations de mise à jour sont produits et joints à une release `v1.4.6` en brouillon

#### Scenario: Version déjà publiée

- **WHEN** `main` reçoit un commit alors que la version déclarée est déjà publiée
- **THEN** rien n'est produit et le workflow se termine sans erreur

#### Scenario: Contribution externe

- **WHEN** une pull request est ouverte sur le dépôt public
- **THEN** aucune release n'est produite et aucun secret n'est accessible

### Requirement: Contrôles bloquants avant compilation

La production SHALL échouer, sans créer ni modifier de release, si un brouillon de
la même version existe déjà ou si un test automatique échoue.

#### Scenario: Brouillon déjà présent

- **WHEN** `main` reçoit un commit alors que la version `1.4.6` est encore en brouillon
- **THEN** la production s'arrête avec un message demandant de supprimer le brouillon ou de changer la version
- **AND** le brouillon existant est inchangé

#### Scenario: Test en échec

- **WHEN** un test backend ou frontend échoue
- **THEN** aucune release n'est créée

### Requirement: Numéro de version croissant

Chaque version produite SHALL porter un numéro supérieur à celui des versions
publiées avant elle, afin que les postes installés la reconnaissent comme plus récente.

#### Scenario: Deux publications successives

- **WHEN** une version est publiée après une autre
- **THEN** un poste équipé de la première détecte la seconde comme une mise à jour

### Requirement: Réglages métier identiques en production automatisée

Une version produite automatiquement SHALL utiliser les mêmes réglages de
compilation que la version livrée au cabinet, en particulier la devise.

#### Scenario: Devise du cabinet

- **WHEN** une version produite automatiquement affiche un montant
- **THEN** il est exprimé en dinars avec trois décimales (`1 800,000 DT`)

### Requirement: Validation humaine avant diffusion

Une version produite SHALL rester en brouillon, invisible des postes installés,
jusqu'à sa publication manuelle.

#### Scenario: Brouillon non diffusé

- **WHEN** la production est terminée mais que la release est encore en brouillon
- **THEN** aucun poste ne la détecte

#### Scenario: Publication

- **WHEN** le développeur publie la release après l'avoir essayée
- **THEN** le tag `v<version>` est créé sur le commit compilé
- **AND** les postes la détectent à leur prochaine recherche

#### Scenario: Retrait d'une version défectueuse

- **WHEN** le développeur retire de la diffusion une version défectueuse
- **THEN** les postes qui ne l'ont pas encore téléchargée ne la reçoivent plus

### Requirement: Signature des versions

Chaque version produite SHALL être signée avec la clé privée de l'éditeur. Cette
clé SHALL NOT figurer dans le dépôt, dans la release ni dans les journaux.
L'installeur SHALL NOT être modifié après sa signature.

#### Scenario: Clé absente

- **WHEN** la clé de signature n'est pas configurée
- **THEN** la production échoue et aucune release incomplète n'est publiée

### Requirement: Absence de secret applicatif dans l'installeur

L'installeur SHALL NOT contenir de secret applicatif (Mailjet, WhatsApp,
fournisseurs d'IA) ni de donnée du cabinet. Ces secrets SHALL rester dans le
`config.ini` de chaque poste.

#### Scenario: Configuration embarquée

- **WHEN** une version est produite
- **THEN** la configuration par défaut qu'elle embarque a tous ses champs de clé et de secret vides
- **AND** la production échoue si l'un d'eux est renseigné

### Requirement: Compilation locale sans secret

Le développeur SHALL pouvoir compiler l'application sur son poste sans posséder
la clé de signature des mises à jour.

#### Scenario: Compilation locale

- **WHEN** le développeur lance la compilation habituelle sans clé de signature
- **THEN** l'installeur local est produit comme auparavant
