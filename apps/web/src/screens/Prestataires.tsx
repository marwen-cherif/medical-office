import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Plus, Search, Store } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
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
import { PrestataireFormDialog } from '@/components/dialogs/PrestataireFormDialog';
import { humanizeError } from '@/lib/errors';
import { useShortcut } from '@/lib/shortcuts';
import { usePrestataires } from '@/hooks/prestataires';
import { getPrestataireTypeLabel } from '@/lib/prestataires';

export function Prestataires() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [page, setPage] = useState(0);
  const [showNew, setShowNew] = useState(false);
  const searchRef = useRef<HTMLInputElement>(null);

  const list = usePrestataires(search, page, typeFilter !== 'all' ? typeFilter : undefined);
  const items = list.data?.items ?? [];

  useShortcut([
    {
      keys: 'alt+n',
      description: 'Nouveau prestataire',
      group: 'Prestataires',
      handler: () => setShowNew(true),
    },
    {
      keys: '/',
      description: 'Rechercher',
      group: 'Prestataires',
      handler: () => searchRef.current?.focus(),
    },
  ]);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">Répertoire des Prestataires</h1>
          <p className="mt-1 text-sm text-muted">
            Gestion des fournisseurs, prothésistes, laboratoires et dépenses associées.
          </p>
        </div>
        <Tooltip label="Nouveau prestataire" shortcut="alt+n">
          <Button onClick={() => setShowNew(true)} className="bg-navy hover:bg-navy/90 text-white gap-2">
            <Plus className="size-4" /> Nouveau prestataire
          </Button>
        </Tooltip>
      </div>

      <Card className="border-line bg-white shadow-xs">
        <CardContent className="p-4 space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative min-w-[220px] flex-1">
              <Search className="absolute left-3 top-2.5 size-4 text-muted" />
              <Input
                ref={searchRef}
                className="pl-9 pr-9"
                placeholder="Rechercher un prestataire…"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(0);
                }}
              />
              <Kbd className="pointer-events-none absolute right-2 top-2.5">/</Kbd>
            </div>
            <div className="w-[220px]">
              <Select
                value={typeFilter}
                onValueChange={(v) => {
                  setTypeFilter(v);
                  setPage(0);
                }}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tous les types</SelectItem>
                  <SelectItem value="prothesiste">Prothésistes / Labos</SelectItem>
                  <SelectItem value="fournisseur">Fournisseurs matériel</SelectItem>
                  <SelectItem value="maintenance">Maintenance</SelectItem>
                  <SelectItem value="unspecified">Non spécifiés (À définir)</SelectItem>
                  <SelectItem value="autre">Autres</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {list.isLoading && <p className="text-sm text-muted">Chargement…</p>}
          {list.isError && <p className="text-sm text-red">{humanizeError(list.error)}</p>}

          <div className="overflow-hidden rounded-md border border-line bg-white">
            <ul className="divide-y divide-line">
              {items.map((p) => {
                const contactName = [p.contact_firstname, p.contact_lastname].filter(Boolean).join(' ') || p.prenom;
                const sub = [contactName ? `Contact: ${contactName}` : null, p.email, p.telephone].filter(Boolean).join(' · ');
                const typeLabel = getPrestataireTypeLabel(p.type);
                const isLab = p.type === 'prothesiste' || p.type?.startsWith('labo_');
                const isFournisseur = p.type === 'fournisseur' || p.type?.startsWith('fournisseur_');
                const isMaintenance = p.type === 'maintenance' || p.type?.startsWith('maintenance_');

                const badgeClass = isLab
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : isFournisseur
                  ? 'bg-amber-50 text-amber-700 border-amber-200'
                  : isMaintenance
                  ? 'bg-purple-50 text-purple-700 border-purple-200'
                  : p.type
                  ? 'bg-blue-50 text-blue-700 border-blue-200'
                  : 'bg-gray-50 text-gray-500 border-gray-200 italic';
                return (
                  <li key={p.id}>
                    <button
                      type="button"
                      onClick={() => navigate(`/prestataires/${p.id}`)}
                      className="flex w-full items-center gap-4 px-4 py-3 text-left transition-colors hover:bg-bg/40"
                    >
                      <div className="flex size-10 shrink-0 items-center justify-center rounded-full bg-navy/10 text-navy">
                        <Store className="size-5" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="truncate font-semibold text-ink">{p.company_name || p.nom}</span>
                          <Badge variant="outline" className={`text-[10px] px-1.5 py-0 ${badgeClass}`}>
                            {typeLabel}
                          </Badge>
                        </div>
                        <div className="truncate text-sm text-muted">{sub || '—'}</div>
                      </div>
                      <span className="shrink-0 text-xs text-muted tabular-nums">#{p.id}</span>
                      <ChevronRight className="size-4 shrink-0 text-muted" />
                    </button>
                  </li>
                );
              })}
              {!list.isLoading && items.length === 0 && (
                <li className="py-6 text-center text-sm text-muted">Aucun prestataire trouvé.</li>
              )}
            </ul>
          </div>

          <div className="pt-2">
            <Pagination total={list.data?.total ?? 0} page={page} onPage={setPage} />
          </div>
        </CardContent>
      </Card>

      {showNew && (
        <PrestataireFormDialog
          target="new"
          onClose={() => setShowNew(false)}
          onCreated={(p) => navigate(`/prestataires/${p.id}`)}
        />
      )}
    </div>
  );
}

