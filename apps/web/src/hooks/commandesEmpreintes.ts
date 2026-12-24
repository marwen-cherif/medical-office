import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { client, unwrap } from '@/lib/api';
import type {
  CommandeEmpreinteIn,
  StatutUpdateIn,
  BulkStatutIn,
} from '@/api/types';

export const ceKeys = {
  all: ['commandes-empreintes'] as const,
  list: (filters: Record<string, unknown>) => ['commandes-empreintes', 'list', filters] as const,
  detail: (id: number) => ['commandes-empreintes', id] as const,
  stats: ['commandes-empreintes', 'stats-prestataires'] as const,
};

export function useCommandesEmpreintes(
  filters: {
    patient_id?: number;
    prestataire_id?: number;
    statut?: string;
    q?: string;
    date_debut?: string;
    date_fin?: string;
  } = {}
) {
  return useQuery({
    queryKey: ceKeys.list(filters),
    queryFn: async () => {
      return unwrap(
        await client.GET('/api/commandes-empreintes', {
          params: { query: filters },
        })
      );
    },
  });
}

export function useCommandeEmpreinte(id: number | null) {
  return useQuery({
    enabled: id != null,
    queryKey: ceKeys.detail(id ?? 0),
    queryFn: async () => {
      return unwrap(
        await client.GET('/api/commandes-empreintes/{commande_id}', {
          params: { path: { commande_id: id! } },
        })
      );
    },
  });
}

export function useLabStats() {
  return useQuery({
    queryKey: ceKeys.stats,
    queryFn: async () => {
      return unwrap(
        await client.GET('/api/commandes-empreintes/stats-prestataires', {})
      );
    },
  });
}

export function useCreateCommandeEmpreinte() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: CommandeEmpreinteIn) => {
      return unwrap(
        await client.POST('/api/commandes-empreintes', { body })
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ceKeys.all });
      qc.invalidateQueries({ queryKey: ['clinical'] });
    },
  });
}

export function useUpdateCommandeEmpreinte() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, body }: { id: number; body: CommandeEmpreinteIn }) => {
      return unwrap(
        await client.PUT('/api/commandes-empreintes/{commande_id}', {
          params: { path: { commande_id: id } },
          body,
        })
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ceKeys.all });
      qc.invalidateQueries({ queryKey: ['clinical'] });
    },
  });
}

export function useUpdateCommandeStatut() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, body }: { id: number; body: StatutUpdateIn }) => {
      return unwrap(
        await client.PUT('/api/commandes-empreintes/{commande_id}/statut', {
          params: { path: { commande_id: id } },
          body,
        })
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ceKeys.all });
      qc.invalidateQueries({ queryKey: ['clinical'] });
    },
  });
}

export function useBulkUpdateStatut() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: BulkStatutIn) => {
      return unwrap(
        await client.POST('/api/commandes-empreintes/bulk-statut', { body })
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ceKeys.all });
      qc.invalidateQueries({ queryKey: ['clinical'] });
    },
  });
}

export function useDeleteCommandeEmpreinte() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => {
      return unwrap(
        await client.DELETE('/api/commandes-empreintes/{commande_id}', {
          params: { path: { commande_id: id } },
        })
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ceKeys.all });
      qc.invalidateQueries({ queryKey: ['clinical'] });
    },
  });
}
