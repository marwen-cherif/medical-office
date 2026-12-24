## Why

Le médecin et le personnel du cabinet médical utilisent actuellement le CRM uniquement depuis l'application desktop Windows (Tauri). Pour consulter les fiches patients, les schémas dentaires, l'historique ou saisir des notes en mobilité (fauteuil de soin, salle d'examen, déplacement dans le cabinet), l'accès via smartphone ou tablette connecté au Wi-Fi local du cabinet est une évolution majeure de praticité.

## What Changes

- Exposer l'API FastAPI et le serveur web React sur le réseau local (`0.0.0.0`) lorsque l'accès Wi-Fi local est activé par le praticien.
- Ajouter un système d'appairage sécurisé (code PIN temporaire / QR Code affiché sur l'application Desktop) pour autoriser l'accès aux appareils mobiles du cabinet sans ouvrir l'accès à tous les équipements du réseau.
- Optimiser l'interface React web pour un affichage responsive et tactile sur smartphones (iOS/Android) et tablettes (iPad/Android).
- Détecter automatiquement l'adresse IP locale de la machine hôte et générer un QR Code / URL d'accès direct (`http://<IP_LOCALE>:<PORT>`).
- Implémenter une authentification basée sur des jetons de session (JWT/Session Token) stockés localement sur le mobile après le scan du QR Code ou la saisie du PIN.
- Restreindre ou désactiver sur mobile les fonctionnalités dépendantes de Microsoft Word COM local (génération directe Word locale exécutée côté serveur avec prévisualisation PDF/JPG sur le mobile).

## Capabilities

### New Capabilities
- `mobile-tablet-wifi-access`: Permet l'accès sécurisé en lecture/écriture au CRM depuis tout appareil mobile (smartphone/tablette) connecté au réseau Wi-Fi local via découverte QR Code/PIN et interface responsive.

### Modified Capabilities

## Impact

- **Backend FastAPI (`apps/api`)** : Ajout de la liaison configurable sur `0.0.0.0`, de la détection de l'adresse IP locale du serveur, de la gestion des jetons d'appairage/sessions mobiles, et des endpoints de validation d'appairage.
- **Frontend React (`apps/web`)** : Adaptation responsive (UI touch-friendly, navigation mobile bottom/drawer, adaptation du schéma dentaire et des fiches patients pour petits écrans), écran de paramétrage desktop avec affichage du QR Code/PIN d'appairage.
- **Tauri / Exécutable Desktop (`apps/web/src-tauri` / `crm-server`)** : Gestion du pare-feu Windows (règles d'inbound sur le port API/Web) et bascule d'exposition réseau local (toggle ON/OFF dans les paramètres du CRM).
