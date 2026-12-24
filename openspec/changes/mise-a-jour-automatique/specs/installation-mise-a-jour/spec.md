# Spec Delta

## MODIFIED Requirements

### Requirement: Détection automatique de l'installation existante

L'installer NSIS SHALL détecter une installation préexistante de l'application
en lisant la valeur `InstallPath` depuis la clé registre
`HKCU\Software\Cabinet CRM` posée lors de la première installation. Si une
installation est détectée, l'installer SHALL proposer une **mise à jour en place**
(dossier existant, sans perte de données). Si aucune installation n'est
détectée, l'installer SHALL procéder à une **installation fraîche** dans le
dossier par défaut (`%LOCALAPPDATA%\Cabinet CRM`). Lorsque l'utilisateur lance
lui-même l'installer, le dossier détecté SHALL être affiché à l'utilisateur pour
confirmation avant la copie. Lorsque la mise à jour est lancée depuis
l'application, l'installer SHALL réutiliser le dossier détecté sans confirmation.

#### Scenario: Mise à jour d'une installation existante

- **WHEN** l'utilisateur lance l'installer et qu'une valeur `InstallPath` est
  présente dans `HKCU\Software\Cabinet CRM`
- **THEN** l'installer affiche le dossier existant détecté et propose la mise à
  jour en place
- **AND** les données utilisateur (`data/`, `output/`, `templates/`,
    `config.ini`) sont préservées

#### Scenario: Installation fraîche

- **WHEN** l'utilisateur lance l'installer et qu'aucune valeur `InstallPath`
  n'est présente au registre
- **THEN** l'installer propose le dossier par défaut `%LOCALAPPDATA%\Cabinet CRM`
  et procède à une installation complète

#### Scenario: Mise à jour lancée depuis l'application

- **WHEN** l'installer est lancé par l'application après le clic de l'utilisateur
- **THEN** il met à jour le dossier `InstallPath` sans poser de question, en
  affichant seulement sa progression
- **AND** les données utilisateur (`data/`, `output/`, `templates/`,
  `config.ini`) sont préservées

## ADDED Requirements

### Requirement: Recherche automatique d'une nouvelle version

L'application installée SHALL rechercher une version plus récente à chaque
démarrage, puis à intervalle régulier tant qu'elle reste ouverte. Cette recherche
SHALL NOT retarder l'ouverture de l'application. Elle SHALL NOT avoir lieu en
développement.

#### Scenario: Nouvelle version publiée

- **WHEN** l'application démarre et qu'une version supérieure à la sienne est publiée
- **THEN** elle détecte cette version sans action de l'utilisateur

#### Scenario: Application déjà à jour

- **WHEN** la dernière version publiée est égale ou antérieure à celle installée
- **THEN** rien n'est téléchargé et aucun message n'apparaît

#### Scenario: Application laissée ouverte

- **WHEN** une version est publiée alors que l'application est ouverte depuis le matin
- **THEN** elle la détecte à la recherche périodique suivante, sans redémarrage

### Requirement: Échec de recherche sans gêne

Un échec de recherche ou de téléchargement SHALL NOT empêcher ni interrompre
l'utilisation de l'application, et SHALL NOT afficher d'erreur à l'utilisateur.
L'application SHALL réessayer à la recherche suivante.

#### Scenario: Poste hors ligne

- **WHEN** l'application démarre sans connexion Internet
- **THEN** elle s'ouvre et fonctionne normalement, sans message d'erreur

#### Scenario: Release sans information de mise à jour

- **WHEN** la dernière release publiée ne contient pas les informations de mise à jour
- **THEN** l'application se comporte comme si aucune version n'était disponible

### Requirement: Téléchargement en arrière-plan et annonce

L'application SHALL télécharger la nouvelle version en arrière-plan, puis SHALL
afficher une notification persistante indiquant le numéro de la version prête et
proposant de redémarrer pour l'installer. Cette notification SHALL NOT apparaître
avant la fin du téléchargement.

#### Scenario: Version prête à installer

- **WHEN** le téléchargement se termine pendant que l'utilisateur travaille
- **THEN** une notification annonce la version prête, sans fermer ni masquer l'écran en cours

#### Scenario: Utilisateur qui reporte

- **WHEN** l'utilisateur choisit « Plus tard »
- **THEN** la notification disparaît et rien n'est installé
- **AND** la mise à jour est proposée de nouveau au prochain démarrage

#### Scenario: Accès par navigateur

- **WHEN** l'interface est ouverte dans un navigateur et non dans l'application installée
- **THEN** aucune notification de mise à jour n'est affichée

### Requirement: Installation en un clic

Quand l'utilisateur accepte la mise à jour, l'application SHALL se fermer,
installer la version téléchargée sans autre question ni droits administrateur,
puis se relancer. Tant que l'application fonctionne, elle SHALL NOT installer une
version sans cette action.

#### Scenario: Mise à jour acceptée

- **WHEN** l'utilisateur clique sur « Redémarrer pour mettre à jour »
- **THEN** l'application se ferme, la nouvelle version s'installe et l'application se rouvre
- **AND** le numéro affiché est celui de la nouvelle version

#### Scenario: Service de fond après la mise à jour

- **WHEN** l'application se rouvre après une mise à jour
- **THEN** le service de fond des rappels est de nouveau actif, dans sa nouvelle version

#### Scenario: Lancement de l'installeur impossible

- **WHEN** Windows refuse de démarrer l'installeur après le clic
- **THEN** l'application reste ouverte et utilisable dans sa version actuelle
- **AND** un message indique que la mise à jour n'a pas pu être lancée

### Requirement: Blocage pendant une opération en cours

L'application SHALL refuser de lancer l'installation tant qu'une génération de
document, une impression ou un envoi est en cours, et SHALL en informer
l'utilisateur. L'opération SHALL rester considérée comme en cours jusqu'à sa fin
réelle, même si l'utilisateur a quitté l'écran qui l'a lancée.

#### Scenario: Génération en cours

- **WHEN** l'utilisateur clique sur « Redémarrer pour mettre à jour » pendant une génération
- **THEN** l'installation n'est pas lancée et un message invite à réessayer ensuite
- **AND** la génération se termine normalement

#### Scenario: Écran quitté pendant un envoi

- **WHEN** un envoi est toujours en cours alors que l'utilisateur a changé d'écran
- **THEN** l'installation reste refusée jusqu'à la fin de l'envoi

### Requirement: Réparation d'une application qui ne démarre plus

Si l'application ne parvient pas à démarrer et qu'une version plus récente est
disponible, elle SHALL l'installer sans confirmation puis se relancer. Sans
version plus récente ou sans connexion, elle SHALL se fermer après avoir signalé
l'échec, comme auparavant.

#### Scenario: Correctif publié après une version défectueuse

- **WHEN** la version installée échoue au démarrage et qu'un correctif est publié
- **THEN** le correctif est installé et l'application se relance

#### Scenario: Aucun correctif disponible

- **WHEN** la version installée échoue au démarrage et qu'elle est la plus récente
- **THEN** l'erreur est affichée et l'application se ferme, sans relance en boucle

### Requirement: Authenticité des mises à jour

L'application SHALL vérifier la signature de la version téléchargée avant de
l'installer, et SHALL rejeter toute version non signée, modifiée ou signée avec
une autre clé que celle de l'éditeur.

#### Scenario: Fichier modifié

- **WHEN** le fichier téléchargé ne correspond pas à sa signature
- **THEN** il n'est pas installé et n'est pas proposé à l'utilisateur

### Requirement: Confidentialité de la recherche de mise à jour

La recherche et le téléchargement SHALL NOT transmettre de donnée patient, de
contenu de configuration ni d'identifiant du cabinet.

#### Scenario: Requête de recherche

- **WHEN** l'application interroge le serveur de versions
- **THEN** la requête ne contient aucune donnée issue de `data/`, `output/`, `templates/` ou `config.ini`
