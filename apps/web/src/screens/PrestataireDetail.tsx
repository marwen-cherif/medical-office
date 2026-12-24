import { useRef, useState } from 'react';
import { NavLink, useNavigate, useParams } from 'react-router-dom';
import { toast } from 'sonner';
import { ArrowLeft, Check, FolderOpen, History, Package, Pencil, Plus, Receipt, Trash2, Upload } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Pagination } from '@/components/common/Pagination';
import { MoneySummary } from '@/components/common/MoneySummary';
import { FloatingActionsMenu } from '@/components/common/FloatingActionsMenu';
import { PrestataireFormDialog } from '@/components/dialogs/PrestataireFormDialog';
import { DepenseDialog } from '@/components/dialogs/DepenseDialog';
import { ReglerDepenseDialog } from '@/components/dialogs/ReglerDepenseDialog';
import { ImportFactureDialog } from '@/components/dialogs/ImportFactureDialog';
import { DepenseReglementsDialog } from '@/components/dialogs/DepenseReglementsDialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ReglementsTab } from './prestataire-detail/ReglementsTab';
import { humanizeError } from '@/lib/errors';
import { ClickToCopy } from '@/components/ui/click-to-copy';
import { useShortcut } from '@/lib/shortcuts';
import { depenseStatut, fmtDevise, getProstheticStatusLabel, isoToFr } from '@/lib/format';
import { Montant } from '@/components/common/Montant';
import {
  useDeleteDepense,
  useDeleteFacture,
  useFactures,
  useOpenFacture,
  usePrestataire,
  useProviderDepenses,
} from '@/hooks/prestataires';
import type { Depense, Prestataire } from '@/api/types';

import { Card, CardContent } from '@/components/ui/card';

/** Fiche prestataire : identité, récap monétaire, factures et dépenses. */
export function PrestataireDetail() {
  const params = useParams();
  const id = Number(params.id);
  const navigate = useNavigate();

  const detailQ = usePrestataire(id);
  const [edit, setEdit] = useState<Prestataire | null>(null);
  const [newDepenseOpen, setNewDepenseOpen] = useState(false);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (file) setPendingFile(file);
  }

  useShortcut([
    {
      keys: 'alt+e',
      description: 'Modifier le prestataire',
      group: 'Fiche prestataire',
      enabled: !!detailQ.data,
      handler: () => detailQ.data && setEdit(detailQ.data.prestataire),
    },
    {
      keys: 'alt+n',
      description: 'Nouvelle dépense',
      group: 'Fiche prestataire',
      enabled: !!detailQ.data,
      handler: () => setNewDepenseOpen(true),
    },
    {
      keys: 'alt+i',
      description: 'Importer une facture',
      group: 'Fiche prestataire',
      enabled: !!detailQ.data,
      handler: () => fileRef.current?.click(),
    },
  ]);

  if (detailQ.isLoading) {
    return <p className="p-8 text-sm text-muted">Chargement…</p>;
  }
  if (detailQ.isError) {
    return <p className="p-8 text-sm text-red">{humanizeError(detailQ.error)}</p>;
  }
  const detail = detailQ.data;
  if (!detail) {
    return <p className="p-8 text-sm text-muted">Prestataire introuvable.</p>;
  }

  const p = detail.prestataire;
  const s = detail.summary;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center gap-3">
        <Button
          variant="outline"
          size="icon"
          aria-label="Retour"
          onClick={() => navigate('/prestataires')}
        >
          <ArrowLeft className="size-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">{p.company_name || p.nom}</h1>
          <p className="text-xs text-muted">Fiche détaillée du prestataire #{p.id}</p>
        </div>
      </div>

      <div className="flex flex-col gap-6 lg:flex-row">
        <aside className="space-y-4 lg:w-72 lg:shrink-0">
          <IdentityCard p={p} />
          <MoneySummary
            layout="column"
            items={[
              { label: 'Total dû', value: s.du },
              { label: 'Réglé', value: s.regle, tone: 'green' },
              { label: 'Reste à payer', value: s.reste, tone: 'amber' },
            ]}
          />
        </aside>

        <div className="min-w-0 flex-1">
          <Tabs defaultValue="factures" className="flex flex-col gap-3">
            <TabsList>
              <TabsTrigger value="factures">Factures</TabsTrigger>
              <TabsTrigger value="depenses">Dépenses</TabsTrigger>
              <TabsTrigger value="reglements">Règlements</TabsTrigger>
            </TabsList>
            <TabsContent value="factures" className="mt-0">
              <FacturesSection key={id} id={id} />
            </TabsContent>
            <TabsContent value="depenses" className="mt-0">
              <DepensesSection key={id} id={id} />
            </TabsContent>
            <TabsContent value="reglements" className="mt-0">
              <ReglementsTab key={id} prestataireId={id} />
            </TabsContent>
          </Tabs>
        </div>
      </div>

      {/* Input de fichier masqué pour l'import de facture */}
      <input
        ref={fileRef}
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        className="hidden"
        onChange={onPick}
      />

      {/* Dialogues centralisés */}
      {edit && <PrestataireFormDialog target={edit} onClose={() => setEdit(null)} />}
      <DepenseDialog open={newDepenseOpen} onClose={() => setNewDepenseOpen(false)} prestataireId={id} />
      <ImportFactureDialog
        file={pendingFile}
        prestataireId={id}
        onClose={() => setPendingFile(null)}
      />

      {/* Menu d'action unifié flottant (FAB) */}
      <FloatingActionsMenu
        label="Actions"
        tooltipLabel="Actions rapides prestataire"
        primaryActions={[
          {
            label: 'Nouvelle dépense',
            icon: Plus,
            shortcut: 'alt+n',
            tone: 'teal',
            onClick: () => setNewDepenseOpen(true),
          },
          {
            label: 'Importer une facture',
            icon: Upload,
            shortcut: 'alt+i',
            tone: 'blue',
            onClick: () => fileRef.current?.click(),
          },
        ]}
        groups={[
          {
            label: 'Dépenses & Factures',
            items: [
              {
                label: 'Nouvelle dépense',
                icon: Plus,
                shortcut: 'alt+n',
                tone: 'teal',
                onClick: () => setNewDepenseOpen(true),
              },
              {
                label: 'Importer une facture',
                icon: Upload,
                shortcut: 'alt+i',
                tone: 'blue',
                onClick: () => fileRef.current?.click(),
              },
            ],
          },
          {
            label: 'Gestion',
            items: [
              {
                label: 'Modifier le prestataire',
                icon: Pencil,
                shortcut: 'alt+e',
                tone: 'default',
                onClick: () => setEdit(p),
              },
            ],
          },
        ]}
      />
    </div>
  );
}

// --- Carte identité ----------------------------------------------------------

function Row({
  label,
  value,
  multiline,
}: {
  label: string;
  value: string | null | undefined;
  multiline?: boolean;
}) {
  return (
    <div className={`flex gap-3 py-1.5 text-sm ${multiline ? 'items-start' : 'items-center'}`}>
      <span className="w-28 shrink-0 text-muted">{label}</span>
      {value ? (
        <ClickToCopy
          text={value}
          multiline={multiline}
          className="min-w-0 flex-1 break-words text-ink"
        />
      ) : (
        <span className="min-w-0 flex-1 text-ink">—</span>
      )}
    </div>
  );
}

function IdentityCard({ p }: { p: Prestataire }) {
  const contactName = [p.contact_firstname, p.contact_lastname].filter(Boolean).join(' ') || p.prenom;
  return (
    <Card className="border-line bg-white shadow-xs">
      <CardContent className="p-4 space-y-1">
        <Row label="Raison sociale" value={p.company_name || p.nom} />
        <Row label="Contact" value={contactName} />
        <Row label="Email" value={p.email} />
        <Row label="Téléphone" value={p.telephone} />
        <Row label="Adresse" value={p.adresse} multiline />
        <Row label="Notes" value={p.notes} multiline />
      </CardContent>
    </Card>
  );
}

// --- Section factures --------------------------------------------------------

function FacturesSection({ id }: { id: number }) {
  const [page, setPage] = useState(0);
  const facturesQ = useFactures(id, page);
  const delFacture = useDeleteFacture(id);
  const openFacture = useOpenFacture();

  const items = facturesQ.data?.items ?? [];

  function onOpen(factureId: number) {
    openFacture.mutate(factureId, {
      onError: (err) => toast.error(humanizeError(err)),
    });
  }

  function onDelete(factureId: number) {
    delFacture.mutate(factureId, {
      onSuccess: () => toast.success('Facture supprimée.'),
      onError: (err) => toast.error(humanizeError(err)),
    });
  }

  return (
    <section>
      {facturesQ.isError && <p className="text-sm text-red">{humanizeError(facturesQ.error)}</p>}

      <div className="overflow-hidden rounded-[var(--radius)] border border-line bg-white">
        <ul className="divide-y divide-line">
          {items.map((f) => {
            const sub = [isoToFr(f.created_at), f.montant != null ? fmtDevise(f.montant) : '']
              .filter(Boolean)
              .join(' · ');
            return (
              <li key={f.id} className="flex items-center gap-3 px-4 py-3">
                <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-navy/10 text-navy">
                  <Receipt className="size-4" />
                </div>
                <button
                  type="button"
                  className="min-w-0 flex-1 text-left"
                  title="Ouvrir la facture"
                  onClick={() => onOpen(f.id)}
                >
                  <div className="truncate font-medium text-ink hover:underline">
                    {f.nom_original || f.fichier}
                  </div>
                  <div className="truncate text-sm text-muted">{sub || '—'}</div>
                </button>
                <Button
                  variant="ghost"
                  size="icon"
                  title="Ouvrir la facture"
                  disabled={openFacture.isPending}
                  onClick={() => onOpen(f.id)}
                >
                  <FolderOpen className="size-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  title="Supprimer"
                  className="text-red"
                  disabled={delFacture.isPending}
                  onClick={() => onDelete(f.id)}
                >
                  <Trash2 className="size-4" />
                </Button>
              </li>
            );
          })}
          {!facturesQ.isLoading && items.length === 0 && (
            <li className="py-6 text-center text-sm text-muted">Aucune facture.</li>
          )}
        </ul>
      </div>

      <div className="mt-3">
        <Pagination total={facturesQ.data?.total ?? 0} page={page} onPage={setPage} />
      </div>
    </section>
  );
}

// --- Section dépenses --------------------------------------------------------

function DepensesSection({ id }: { id: number }) {
  const [page, setPage] = useState(0);
  const [regler, setRegler] = useState<Depense | null>(null);
  const [history, setHistory] = useState<Depense | null>(null);

  const depensesQ = useProviderDepenses(id, page);
  const delDepense = useDeleteDepense(id);

  const items = (depensesQ.data?.items ?? []) as Depense[];

  function onDelete(depenseId: number) {
    delDepense.mutate(depenseId, {
      onSuccess: () => toast.success('Dépense supprimée.'),
      onError: (err) => toast.error(humanizeError(err)),
    });
  }

  return (
    <section>
      {depensesQ.isError && <p className="text-sm text-red">{humanizeError(depensesQ.error)}</p>}

      <div className="overflow-hidden rounded-[var(--radius)] border border-line bg-white">
        <ul className="divide-y divide-line">
          {items.map((d) => {
            const st = depenseStatut(d.statut);
            const sub = [d.libelle, isoToFr(d.date_echeance)].filter(Boolean).join(' · ');
            return (
              <li key={d.id} className="flex items-start sm:items-center gap-3 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <Montant value={d.montant} bold tone="ink" className="block" />
                  <div className="text-xs text-muted tabular-nums">
                    réglé {fmtDevise(d.montant_regle)} · reste {fmtDevise(d.reste)}
                  </div>
                  {sub && <div className="truncate text-sm text-muted">{sub}</div>}

                  {d.commande_reference && (
                    <div className="mt-1.5 flex items-center gap-2 flex-wrap">
                      <NavLink
                        to={`/commandes-empreintes?q=${encodeURIComponent(d.commande_reference)}`}
                        className="inline-flex items-center gap-1 font-mono text-xs font-semibold text-navy bg-navy/10 hover:bg-navy/20 px-2 py-0.5 rounded border border-navy/20 transition-colors"
                        title="Ouvrir le Carnet de Commandes avec cette référence"
                      >
                        <Package className="size-3" />
                        {d.commande_reference}
                      </NavLink>
                      {(d.commande_patient_nom || d.commande_nature_travail) && (
                        <span className="text-xs text-ink flex items-center gap-1.5 flex-wrap">
                          {d.commande_patient_nom && (
                            <span className="font-medium text-ink">
                              Patient:{' '}
                              {d.commande_patient_id ? (
                                <NavLink
                                  to={`/patients/${d.commande_patient_id}`}
                                  className="font-semibold text-navy hover:underline"
                                  title="Voir la fiche du patient"
                                >
                                  {d.commande_patient_nom.toUpperCase()} {d.commande_patient_prenom}
                                </NavLink>
                              ) : (
                                `${d.commande_patient_nom.toUpperCase()} ${d.commande_patient_prenom}`
                              )}
                            </span>
                          )}
                          {d.commande_nature_travail && (
                            <span>• {d.commande_nature_travail}</span>
                          )}
                          {d.commande_dents && (
                            <span className="text-muted">(Dents: {d.commande_dents})</span>
                          )}
                          {d.commande_statut && (
                            <Badge variant="outline" className="text-[10px] py-0 px-1">
                              {getProstheticStatusLabel(d.commande_statut)}
                            </Badge>
                          )}
                        </span>
                      )}
                    </div>
                  )}
                </div>
                <Badge variant={st.variant}>{st.label}</Badge>
                <div className="flex shrink-0 items-center gap-1">
                  {d.statut !== 'regle' && (
                    <Button
                      variant="ghost"
                      size="icon"
                      title="Régler"
                      className="text-green"
                      onClick={() => setRegler(d)}
                    >
                      <Check className="size-4" />
                    </Button>
                  )}
                  {d.montant_regle > 0 && (
                    <Button
                      variant="ghost"
                      size="icon"
                      title="Consulter les règlements"
                      className="text-navy"
                      onClick={() => setHistory(d)}
                    >
                      <History className="size-4" />
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="icon"
                    title="Supprimer"
                    className="text-red"
                    disabled={delDepense.isPending}
                    onClick={() => onDelete(d.id)}
                  >
                    <Trash2 className="size-4" />
                  </Button>
                </div>
              </li>
            );
          })}
          {!depensesQ.isLoading && items.length === 0 && (
            <li className="py-6 text-center text-sm text-muted">Aucune dépense.</li>
          )}
        </ul>
      </div>

      <div className="mt-3">
        <Pagination total={depensesQ.data?.total ?? 0} page={page} onPage={setPage} />
      </div>

      <ReglerDepenseDialog depense={regler} prestataireId={id} onClose={() => setRegler(null)} />
      <DepenseReglementsDialog depense={history} onClose={() => setHistory(null)} />
    </section>
  );
}

