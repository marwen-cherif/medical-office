import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster, toast } from 'sonner';
import { client } from '@/lib/api';
import { useAppUpdate } from './appUpdate';

const READY = 'La version 1.4.6.62 est prête';
const INSTALL = 'Redémarrer pour mettre à jour';

function Harness() {
  useAppUpdate();
  return <Toaster />;
}

function renderHarness() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Harness />
    </QueryClientProvider>
  );
}

function mockShell(install: () => Promise<unknown> = () => Promise.resolve()) {
  const invoke = vi.fn((command: string) =>
    command === 'pending_update' ? Promise.resolve('1.4.6-62') : install()
  );
  window.__TAURI__ = { core: { invoke: invoke as never } };
  return invoke;
}

function mockBusy(busy: boolean) {
  vi.spyOn(client, 'GET').mockResolvedValue({ data: { busy }, response: new Response() } as never);
}

describe('useAppUpdate', () => {
  beforeEach(() => {
    window.matchMedia ??= vi.fn().mockReturnValue({ matches: false, addEventListener: vi.fn() });
  });

  afterEach(() => {
    toast.dismiss();
    cleanup();
    vi.restoreAllMocks();
    delete window.__TAURI__;
  });

  it('installe la version prête au clic', async () => {
    const invoke = mockShell();
    mockBusy(false);
    renderHarness();
    fireEvent.click(await screen.findByText(INSTALL));
    await waitFor(() => expect(invoke).toHaveBeenCalledWith('install_update'));
  });

  it("refuse pendant une opération et garde l'annonce", async () => {
    const invoke = mockShell();
    mockBusy(true);
    renderHarness();
    fireEvent.click(await screen.findByText(INSTALL));
    expect(await screen.findByText(/est en cours/)).toBeInTheDocument();
    expect(invoke).not.toHaveBeenCalledWith('install_update');
    expect(screen.getByText(READY)).toBeInTheDocument();
  });

  it("signale l'échec du lancement et garde l'annonce", async () => {
    mockShell(() => Promise.reject('refusé'));
    mockBusy(false);
    renderHarness();
    fireEvent.click(await screen.findByText(INSTALL));
    expect(await screen.findByText(/n’a pas pu être lancée/)).toBeInTheDocument();
    expect(screen.getByText(READY)).toBeInTheDocument();
  });

  it('« Plus tard » masque sans installer', async () => {
    const invoke = mockShell();
    renderHarness();
    fireEvent.click(await screen.findByText('Plus tard'));
    await waitFor(() => expect(screen.queryByText(READY)).not.toBeInTheDocument());
    expect(invoke).not.toHaveBeenCalledWith('install_update');
  });

  it("n'affiche rien dans un navigateur", async () => {
    renderHarness();
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(screen.queryByText(/est prête/)).not.toBeInTheDocument();
  });
});
