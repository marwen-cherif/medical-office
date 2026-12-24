## 1. Infrastructure Backend & Réseau

- [ ] 1.1 Ajouter la détection de l'IP v4 locale principale du PC hôte dans `apps/api` (module socket / netifaces).
- [ ] 1.2 Mettre à jour la configuration d'écoute Uvicorn/FastAPI pour supporter l'option d'exposition `0.0.0.0` activable par paramètre.
- [ ] 1.3 Implémenter le stockage et le contrôle du jeton secret / PIN d'appairage dans la base SQLite (`cabinet.db`).
- [ ] 1.4 Créer les endpoints d'appairage FastAPI (`/api/auth/pair`, `/api/auth/verify-pin`, `/api/auth/devices`).
- [ ] 1.5 Implémenter le middleware de vérification du jeton de session JWT/mobile sur les routes de l'API.

## 2. Interface Desktop Paramétrage & QR Code

- [ ] 2.1 Ajouter la section "Accès Mobile / Wi-Fi" dans la page de Paramétrage de l'application Desktop (`apps/web`).
- [ ] 2.2 Intégrer un générateur de QR Code (ex: `qrcode.react` / SVG) affichant l'URL d'appairage locale et le secret temporaire.
- [ ] 2.3 Afficher le code PIN à 6 chiffres à côté du QR Code pour la saisie manuelle.
- [ ] 2.4 Ajouter le composant de gestion et révocation des terminaux mobiles connectés (liste des appareils appairés avec bouton Supprimer).
- [ ] 2.5 Ajouter la gestion des règles du pare-feu Windows via Tauri sidecar ou script lors du switch de l'option d'exposition.

## 3. Ergonomie & Responsive Frontend Mobile

- [ ] 3.1 Créer l'écran d'accueil d'appairage mobile (`/mobile/pair`) pour la saisie du PIN et la sauvegarde du jeton de session.
- [ ] 3.2 Adapter la mise en page React (`apps/web`) avec une barre de navigation inférieure (`BottomNav`) active sur les résolutions mobiles (`< 768px`).
- [ ] 3.3 Revoir l'affichage des fiches patients et des historiques pour une consultation confortable en colonne unique sur smartphone.
- [ ] 3.4 Optimiser les interactions tactiles (`pointer events`) sur le schéma dentaire pour une utilisation précise au doigt ou stylet sur tablette.
- [ ] 3.5 Adapter le flux d'impression et de génération des notes d'honoraires pour retourner l'aperçu PDF/JPG directement au navigateur mobile.
- [ ] 3.6 Implémenter l'intégration de la Web Share API (`navigator.share`) et du téléchargement direct pour remplacer la copie de presse-papier Windows sur mobile.

## 4. Tests & Validation

- [ ] 4.1 Tester l'appairage Wi-Fi réel depuis un smartphone (iOS / Android) connecté sur le même réseau local.
- [ ] 4.2 Vérifier la tentative d'accès non autorisé depuis un appareil tiers sans jeton (vérification du HTTP 401).
- [ ] 4.3 Tester la révocation d'un appareil connecté depuis le Desktop et s'assurer du blocage immédiat sur le mobile.
- [ ] 4.4 Tester le déclenchement de la boîte de partage native (`navigator.share`) sur iOS et Android lors du clic sur le bouton de partage de document.
