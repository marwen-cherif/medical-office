import { render, screen, within } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { LabStatsCards } from './LabStatsCards';

const lab = {
  total_commandes: 0,
  total_livrees: 0,
  taux_ponctualite: 100,
  delai_moyen_reel: 0,
  taux_retouche: 0,
  total_engage: 0,
  score_qualite: 100,
};

vi.mock('@/hooks/commandesEmpreintes', () => ({
  useLabStats: () => ({
    isLoading: false,
    data: {
      items: [
        { ...lab, prestataire_id: 1, prestataire_nom: 'Labo sans commande' },
        { ...lab, prestataire_id: 2, prestataire_nom: 'Labo en attente', total_commandes: 2 },
        { ...lab, prestataire_id: 3, prestataire_nom: 'Labo actif', total_commandes: 2, total_livrees: 1 },
      ],
    },
  }),
}));

it('ne note un labo qu’à partir de sa première livraison', () => {
  render(<LabStatsCards />);
  const row = (name: string) => within(screen.getByText(name).closest('tr')!);

  expect(row('Labo sans commande').getByText('Pas encore noté')).toBeInTheDocument();
  expect(row('Labo sans commande').getAllByText('—')).toHaveLength(3);
  expect(row('Labo en attente').getByText('Pas encore noté')).toBeInTheDocument();
  expect(row('Labo en attente').getByText('0%')).toBeInTheDocument();
  expect(row('Labo actif').getByText(/100% - Excellent/)).toBeInTheDocument();
});
