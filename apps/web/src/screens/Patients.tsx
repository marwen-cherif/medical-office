import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { ChevronRight, Download, Plus, Search } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent } from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Pagination } from '@/components/common/Pagination';
import { Tooltip } from '@/components/common/Tooltip';
import { Kbd } from '@/components/common/Kbd';
import { PatientFormDialog } from '@/components/dialogs/PatientFormDialog';
import { humanizeError } from '@/lib/errors';
import { useShortcut } from '@/lib/shortcuts';
import { useExportPatients, usePatients } from '@/hooks/patients';
import type { Patient } from '@/api/types';

function initials(p: Patient): string {
  return `${(p.nom?.[0] ?? '').toUpperCase()}${(p.prenom?.[0] ?? '').toUpperCase()}` || '?';
}

export function Patients() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [filtre, setFiltre] = useState('tous');
  const [page, setPage] = useState(0);
  const [dialog, setDialog] = useState<Patient | 'new' | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const list = usePatients(search, filtre, page);
  const exportPatients = useExportPatients();

  function onExport() {
    exportPatients.mutate(
      { search, filtre },
      {
        onSuccess: (r) =>
          toast.success(`${r.count} patient(s) exporté(s). Le fichier s'ouvre dans Excel.`, {
            description: r.path,
          }),
        onError: (e) => toast.error(humanizeError(e)),
      }
    );
  }

  useShortcut([
    {
      keys: 'alt+n',
      description: 'Nouveau patient',
      group: 'Patients',
      handler: () => setDialog('new'),
    },
    {
      keys: '/',
      description: 'Rechercher',
      group: 'Patients',
      handler: () => searchRef.current?.focus(),
    },
  ]);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">Gestion des Patients</h1>
          <p className="mt-1 text-sm text-muted">
            Consultez les fiches patients, actes, paiements et historique des soins.
          </p>
        </div>
        <Tooltip label="Nouveau patient" shortcut="alt+n">
          <Button onClick={() => setDialog('new')} className="bg-navy hover:bg-navy/90 text-white gap-2">
            <Plus className="size-4" /> Nouveau patient
          </Button>
        </Tooltip>
      </div>

      <Card className="border-line bg-white shadow-xs">
        <CardContent className="p-4 space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="absolute left-3 top-2.5 size-4 text-muted" />
              <Input
                ref={searchRef}
                className="pl-9 pr-9"
                placeholder="Rechercher un patient…"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(0);
                }}
              />
              <Kbd className="pointer-events-none absolute right-2 top-2.5">/</Kbd>
            </div>
            <div className="w-[200px]">
              <Select
                value={filtre}
                onValueChange={(v) => {
                  setFiltre(v);
                  setPage(0);
                }}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="tous">Tous les patients</SelectItem>
                  <SelectItem value="impayes">Avec impayés</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <Button
              variant="secondary"
              onClick={onExport}
              disabled={exportPatients.isPending || !list.data?.total}
            >
              <Download className="size-4" /> Exporter
            </Button>
          </div>

          {list.isLoading && <p className="text-sm text-muted">Chargement…</p>}
          {list.isError && <p className="text-sm text-red">{humanizeError(list.error)}</p>}

          <div className="overflow-hidden rounded-md border border-line bg-white">
            {(list.data?.items ?? []).map((p) => (
              <button
                key={p.id}
                onClick={() => navigate(`/patients/${p.id}`)}
                className="flex w-full items-center gap-3 border-b border-line px-4 py-3 text-left last:border-b-0 hover:bg-bg/40 transition-colors"
              >
                <div className="flex size-10 shrink-0 items-center justify-center rounded-full bg-navy/10 text-sm font-semibold text-navy">
                  {initials(p)}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate font-semibold text-ink">{p.display}</div>
                  <div className="truncate text-sm text-muted">
                    {[p.email, p.telephone].filter(Boolean).join(' · ') || '—'}
                  </div>
                </div>
                <span className="text-xs text-muted">#{p.id}</span>
                <ChevronRight className="size-4 text-muted" />
              </button>
            ))}
            {list.data?.items.length === 0 && (
              <div className="py-10 text-center text-muted">Aucun patient trouvé.</div>
            )}
          </div>

          <div className="pt-2">
            <Pagination total={list.data?.total ?? 0} page={page} onPage={setPage} />
          </div>
        </CardContent>
      </Card>

      <PatientFormDialog
        target={dialog}
        onClose={() => setDialog(null)}
        onCreated={(p) => navigate(`/patients/${p.id}`)}
      />
    </div>
  );
}

