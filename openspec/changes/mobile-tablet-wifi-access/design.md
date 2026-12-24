## Context

L'application CRM Médical actuelle tourne sous Windows via une architecture monorepo :
- Frontend React (Vite + TypeScript + Tailwind CSS v4) embarqué dans un wrapper desktop Tauri.
- Backend sidecar FastAPI (Python) communiquant avec une base SQLite localisée dans `data/cabinet.db`.
- Moteur de génération de documents basé sur Microsoft Word COM (`win32com`) et PyMuPDF.

Actuellement, le serveur FastAPI et l'application web sont liés uniquement sur l'interface locale de bouclage (`127.0.0.1`). Pour permettre aux smartphones et tablettes (iOS, Android, iPadOS) connectés au réseau Wi-Fi local du cabinet d'accéder aux données médicales et de gérer les patients, nous devons proposer une architecture réseau locale sécurisée, zéro-configuration côté mobile, et hautement ergonomique.

## Goals / Non-Goals

**Goals:**
- Permettre l'accès au CRM depuis tout smartphone ou tablette connecté au même réseau Wi-Fi local que l'ordinateur du cabinet.
- Assurer un appairage ultra-simple via scan de QR Code ou code PIN à 6 chiffres affiché sur l'écran du PC principal.
- Garantir la sécurité de la base de données médicale contre les accès non autorisés sur le LAN du cabinet via authentification JWT / Jeton de session.
- Offrir une expérience utilisateur responsive et touch-friendly (navigation mobile, schéma dentaire adapté aux doigts/stylet).
- Conserver l'exécution des tâches lourdes et des dépendances Windows (Word COM) sur le PC serveur principal, tout en restituant les résultats (PDF/JPG) sur le mobile.

**Non-Goals:**
- Créer des applications natives iOS / Android dédiées sur les stores (App Store / Google Play). L'accès se fait via PWA / navigateur mobile standard.
- Permettre l'accès à distance hors du réseau local (via Internet / Cloud) dans cette version (limité strictement au réseau Wi-Fi du cabinet pour des raisons de confidentialité et de simplicité).

## Decisions

### 1. Bascule d'exposition réseau (`0.0.0.0`) et détection d'IP locale
- **Décision** : Le serveur FastAPI et Vite/Web peuvent être lancés ou configurés pour écouter sur `0.0.0.0` avec un port fixe (`8550` pour l'API / Web). Une fonction utilitaire Python (`socket.gethostbyname` / `netifaces`) détecte automatiquement l'IP locale du PC (ex: `192.168.1.50`).
- **Raison** : Évite d'imposer au médecin la saisie manuelle d'IPs dans des fichiers de configuration.
- **Alternatives examinées** : mDNS / Bonjour (`cabinet.local`). Rejeté comme solution unique car la résolution mDNS est parfois instable selon la configuration des routeurs Wi-Fi/box internet des cabinets. L'accès direct par IP avec QR Code est garanti 100% fonctionnel.

### 2. Mécanisme d'appairage par QR Code & Code PIN avec jetons JWT
- **Décision** : L'accès par défaut sans jeton renvoie HTTP 401. Lorsque le médecin ouvre "Accès Mobile" sur le PC, l'API génère un `pairing_code` temporaire (PIN à 6 chiffres ou secret dans l'URL du QR Code). Le mobile soumet ce code et reçoit un `session_token` (JWT) conservé dans le `localStorage` du navigateur mobile.
- **Raison** : Empêche tout patient ou appareil tiers connecté au Wi-Fi invités du cabinet d'accéder aux fiches médicales sans validation explicite du médecin.
- **Alternatives examinées** : Authentification par mot de passe utilisateur classique. Rejeté car trop lourd au quotidien au fauteuil de soin ; le scan de QR Code prend 2 secondes.

### 3. Adaptation de l'interface React web (Responsive & Layout Tactile)
- **Décision** : Utiliser les contraintes de responsive de Tailwind CSS v4, coupler la navigation latérale Desktop à une barre de navigation inférieure (`BottomNav`) ou un `Drawer` en mode mobile (`< 768px`), et adapter le composant de schéma dentaire pour supporter les événements tactiles (`pointer events`).
- **Raison** : Offre une expérience native sur tablette et smartphone sans réécrire l'application frontend.

### 4. Délégation des traitements Word COM & Impression
- **Décision** : Toutes les opérations nécessitant Microsoft Word COM (`doc_filler.py`) restent exécutées sur le PC principal. Lorsqu'une note d'honoraires est créée depuis un mobile, le serveur génère le document sur le PC et renvoie immédiatement l'aperçu PDF/JPG sur le mobile.
- **Raison** : Les mobiles sous iOS/Android ne possèdent pas Word COM. Le PC hôte agit comme serveur de traitement central.

## Risks / Trade-offs

- **[Isolation Wi-Fi / Pare-feu Windows]** → *Risque* : Le pare-feu Windows peut bloquer les requêtes entrantes sur le port 8550 si la règle d'inbound n'est pas créée lors de l'installation ou de l'activation.
  *Mitigation* : Ajouter un script/commande dans l'application Tauri pour vérifier et proposer l'ajout de la règle pare-feu Windows (`netsh advfirewall firewall add rule...`) lors de l'activation de l'accès Wi-Fi.

- **[Changement d'adresse IP dynamique (DHCP)]** → *Risque* : L'IP du PC hôte peut changer si la box Wi-Fi redémarre (DHCP lease expiry).
  *Mitigation* : L'application Desktop rafraîchit l'IP affichée et le QR Code à chaque ouverture du panneau de paramétrage. Si l'IP change, un simple rescan du nouveau QR Code réappaire l'appareil.

## Migration Plan

1. **Phase 1 Backend** : Implémenter les modules de gestion d'IP, d'appairage (PIN/QR Code) et le middleware d'authentification par jeton dans `apps/api`.
2. **Phase 2 UI Desktop** : Ajouter l'onglet de configuration "Accès Mobile / Wi-Fi" dans le CRM Desktop avec le bouton d'activation, l'affichage du QR Code et la liste des appareils appairés.
3. **Phase 3 UI Mobile** : Adapter le layout React (`apps/web`) pour le responsive mobile/tablette, ajouter la page d'accueil d'appairage par PIN/QR Code.
4. **Phase 4 Tests & Validation** : Valider la connexion Wi-Fi réelle sur tablette iPad/Android et smartphone.

## Open Questions

- Souhaite-t-on autoriser la prise de photos directement depuis la caméra du smartphone pour l'ajouter immédiatement à la fiche patient (ex: photo clinique/radio) ? (À traiter dans une évolution dédiée).
