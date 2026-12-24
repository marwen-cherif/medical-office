import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { client } from '@/lib/api';
import { DocumentsDirCard } from './DocumentsDirCard';

const DRIVE = 'G:\\Mon Drive\\Cabinet-CRM';
const LOCAL = { path: 'C:\\CRM', is_custom: false, available: true, template_count: 2 };

function renderCard(data: object) {
  window.matchMedia ??= vi.fn().mockReturnValue({ matches: false, addEventListener: vi.fn() });
  vi.spyOn(client, 'GET').mockResolvedValue({ data, response: new Response() } as never);
  render(
    <QueryClientProvider client={new QueryClient()}>
      <DocumentsDirCard />
      <Toaster />
    </QueryClientProvider>
  );
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

it('enregistre le dossier saisi et annonce les modèles trouvés', async () => {
  renderCard(LOCAL);
  const put = vi.spyOn(client, 'PUT').mockResolvedValue({
    data: { path: DRIVE, is_custom: true, available: true, template_count: 5 },
    response: new Response(),
  } as never);
  await screen.findByText('2 modèle(s) dans ce dossier.');

  fireEvent.change(screen.getByLabelText('Chemin du dossier'), { target: { value: DRIVE } });
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer' }));

  await screen.findByText('Dossier enregistré : 5 modèle(s) trouvé(s).');
  expect(put).toHaveBeenCalledWith('/api/settings/documents-dir', { body: { path: DRIVE } });
});

it('affiche le motif exact du refus et garde la saisie', async () => {
  renderCard(LOCAL);
  vi.spyOn(client, 'PUT').mockResolvedValue({
    error: { error: { code: 'DOCUMENTS_DIR', message: 'Dossier introuvable : X:\\' } },
    response: new Response(null, { status: 400 }),
  } as never);
  const input = screen.getByLabelText('Chemin du dossier');

  fireEvent.change(input, { target: { value: 'X:\\' } });
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer' }));

  await screen.findByText('Dossier introuvable : X:\\');
  expect(input).toHaveValue('X:\\');
});

it('signale un dossier devenu inaccessible', async () => {
  renderCard({ path: DRIVE, is_custom: true, available: false, template_count: 0 });

  await screen.findByText(/Dossier inaccessible/);
  await waitFor(() => expect(screen.getByLabelText('Chemin du dossier')).toHaveValue(DRIVE));
});
