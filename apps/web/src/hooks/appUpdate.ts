/**
 * Annonce d'une mise à jour prête. La recherche, le téléchargement et l'installation
 * sont faits par la coquille Tauri (src-tauri/src/updates.rs) ; dans un navigateur,
 * `window.__TAURI__` est absent et rien ne s'affiche.
 */
import { useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import { client, unwrap } from '@/lib/api';

declare global {
  interface Window {
    __TAURI__?: { core: { invoke<T>(command: string): Promise<T> } };
  }
}

async function installUpdate() {
  try {
    const { busy } = unwrap(await client.GET('/api/health'));
    if (busy) {
      toast.warning('Une génération, une impression ou un envoi est en cours.', {
        description: 'Réessayez la mise à jour une fois l’opération terminée.',
      });
      return;
    }
    // Ne rend la main qu'en cas d'échec : l'application se ferme avant.
    await window.__TAURI__!.core.invoke('install_update');
  } catch {
    toast.error('La mise à jour n’a pas pu être lancée.', {
      description: 'Vous pouvez continuer à travailler avec la version actuelle.',
    });
  }
}

export function useAppUpdate() {
  const { data: version } = useQuery({
    queryKey: ['pending-update'] as const,
    queryFn: () => window.__TAURI__!.core.invoke<string | null>('pending_update'),
    enabled: !!window.__TAURI__,
    refetchInterval: 5 * 60_000,
  });

  useEffect(() => {
    if (!version) return;
    // Tauri écrit « 1.4.6-62 », le reste de l'application « 1.4.6.62 ».
    toast.info(`La version ${version.replace('-', '.')} est prête`, {
      id: 'app-update',
      duration: Infinity,
      // Elle reste affichée : ne pas couvrir les actions en haut et en bas à droite.
      position: 'bottom-center',
      // Boutons sous le texte, sinon la largeur fixe du toast écrase celui-ci.
      style: { flexWrap: 'wrap' },
      classNames: { content: 'basis-[85%]' },
      description: 'Enregistrez votre saisie avant de redémarrer.',
      action: {
        label: 'Redémarrer pour mettre à jour',
        onClick: (event) => {
          event.preventDefault(); // l'annonce reste affichée si l'installation est refusée
          void installUpdate();
        },
      },
      cancel: { label: 'Plus tard', onClick: () => {} },
    });
  }, [version]);
}
