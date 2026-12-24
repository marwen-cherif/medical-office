## ADDED Requirements

### Requirement: Exposition Réseau Local et Détection IP
Le système desktop (FastAPI / Web) MUST pouvoir être configuré pour lier ses ports HTTP sur l'adresse réseau `0.0.0.0` afin d'être accessible depuis les autres équipements du réseau Wi-Fi local du cabinet. Le système SHALL détecter automatiquement l'adresse IPv4 locale principale de l'hôte Windows et fournir une URL complète d'accès.

#### Scenario: Activation de l'exposition réseau local
- **WHEN** le médecin active l'option "Autoriser l'accès mobile sur le réseau Wi-Fi local" dans les réglages de l'application desktop
- **THEN** le serveur FastAPI écoute sur `0.0.0.0:8550`, la règle de pare-feu Windows appropriée est activée et l'adresse IP locale (ex: `http://192.168.1.50:8550`) s'affiche dans les paramètres.

#### Scenario: Désactivation de l'accès réseau local
- **WHEN** le médecin désactive l'option "Autoriser l'accès mobile sur le réseau Wi-Fi local"
- **THEN** le serveur restreint immédiatement son écoute à `127.0.0.1` et bloque toute connexion externe arrivant par l'interface réseau Wi-Fi.

### Requirement: Appairage Sécurisé Mobile via QR Code ou PIN
Le système MUST exiger un mécanisme d'appairage avant de délivrer tout jeton d'accès aux données médicales pour un appareil mobile (smartphone ou tablette) connecté au réseau Wi-Fi local.

#### Scenario: Génération et affichage du QR Code d'appairage sur le Desktop
- **WHEN** le médecin ouvre la section "Accès Mobile / Tablette" dans l'application desktop
- **THEN** le système affiche un QR Code contenant l'URL d'appairage avec l'IP locale du serveur et un jeton d'appairage à durée limitée, ainsi qu'un code PIN à 6 chiffres.

#### Scenario: Appairage réussi depuis un smartphone ou une tablette
- **WHEN** un praticien flashe le QR Code avec un mobile connecté au Wi-Fi du cabinet ou saisit le code PIN sur la page d'accueil mobile
- **THEN** le système valide l'appairage, génère un jeton de session sécurisé stocké dans le navigateur du mobile et redirige vers le tableau de bord du CRM.

#### Scenario: Tentative d'accès sans appairage ou PIN invalide
- **WHEN** un équipement du réseau tente d'accéder aux endpoints API du CRM sans jeton de session valide ou avec un PIN incorrect
- **THEN** l'API FastAPI rejette la requête avec un code HTTP 401 Unauthorized et l'interface mobile affiche un écran de demande d'appairage.

### Requirement: Gestion de Session Mobile
Le système SHALL maintenir la session d'un appareil mobile appairé jusqu'à sa révocation manuelle depuis l'application desktop ou son expiration pour inactivité.

#### Scenario: Consultation des appareils appairés sur le Desktop
- **WHEN** le médecin consulte la liste des appareils mobiles autorisés dans les réglages Desktop
- **THEN** le système affiche la liste des terminaux appairés (nom de l'appareil, adresse IP locale, date de dernière activité) avec un bouton de révocation explicite.

#### Scenario: Révocation d'un accès mobile
- **WHEN** le médecin clique sur "Révoquer" à côté d'un appareil mobile donné sur le Desktop
- **THEN** le jeton de session correspondant est invalidé côté backend et toute requête ultérieure depuis ce mobile est immédiatement bloquée.

### Requirement: Interface Responsive et Navigation Adaptée
L'interface utilisateur React (`apps/web`) MUST adapter ses dispositions et composants graphiques pour offrir une ergonomie fluide sur les écrans tactiles mobiles et tablettes (smartphones et iPad/Android).

#### Scenario: Consultation d'une fiche patient sur smartphone
- **WHEN** le médecin ou l'assistant ouvre une fiche patient depuis un smartphone
- **THEN** l'interface affiche une disposition responsive en colonne unique avec une barre de navigation inférieure (Bottom Navigation), des boutons tactiles agrandis et une consultation fluide de l'historique et du schéma dentaire.

#### Scenario: Interaction tactile sur le schéma dentaire
- **WHEN** l'utilisateur interagit avec le schéma dentaire sur une tablette ou un smartphone
- **THEN** les zones dentaires répondent au toucher avec un feedback visuel immédiat sans décalage de ciblage.

### Requirement: Partage Natif Mobile et Actions sur les Documents
Sur les appareils mobiles et tablettes, le système MUST remplacer les actions natives Windows (ex: copie dans le presse-papier Windows `CF_HDROP`) par des actions compatibles mobiles : le partage via la Web Share API native (`navigator.share`) et le téléchargement direct de fichiers.

#### Scenario: Action de partage d'un document généré sur mobile
- **WHEN** l'utilisateur clique sur l'action de partage d'un document PDF ou JPG depuis un mobile ou une tablette
- **THEN** le système déclenche la boîte de dialogue de partage native de l'OS (`navigator.share`) permettant d'envoyer le document directement via WhatsApp, Mail ou l'application Fichiers du mobile.

#### Scenario: Téléchargement direct d'un document sur mobile
- **WHEN** la Web Share API n'est pas disponible ou à la demande de l'utilisateur sur mobile
- **THEN** le système télécharge le fichier PDF/JPG directement dans la mémoire de stockage du mobile.

### Requirement: Gestion des Fonctionnalités Serveur Desktop
Le système SHALL déléguer la génération de documents Word/PDF au serveur desktop tout en offrant la prévisualisation et le téléchargement direct des fichiers générés sur le mobile.

#### Scenario: Demande de génération de note d'honoraires depuis une tablette
- **WHEN** l'utilisateur valide la génération d'une note d'honoraires depuis une tablette connectée en Wi-Fi
- **THEN** le serveur FastAPI exécuté sur le PC Windows génère le document via Word COM, puis retourne la version PDF/JPG au mobile pour prévisualisation et confirmation.
