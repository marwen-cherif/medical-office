import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import {
  Banknote,
  Calendar,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileText,
  FolderKanban,
  Layers,
  PackageCheck,
  PackagePlus,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
  X,
  XCircle,
} from 'lucide-react';
import { getNextStatusTransitions } from '@/lib/prostheticStateMachine';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { humanizeError } from '@/lib/errors';
import { fmtDevise, getProstheticStatusLabel, isoToFr, parseDents } from '@/lib/format';
import { Montant } from '@/components/common/Montant';
import {
  useClinical,
  useDeletePaiement,
  useDeletePlan,
  useDeletePrestation,
} from '@/hooks/clinical';
import { useUpdateCommandeStatut } from '@/hooks/commandesEmpreintes';
import type { Paiement, Plan, Prestation } from '@/api/types';
import { useShortcut } from '@/lib/shortcuts';
import { OdontogrammeClinique } from '@/components/common/OdontogrammeClinique';
import { Tooltip } from '@/components/common/Tooltip';
import { RowActions } from '@/components/common/RowActions';
import { CommandeDialog } from '@/components/commandes/CommandeDialog';
import { GenerateDialog } from './GenerateDialog';
import { PlanDialog } from './PlanDialog';
import { PrestationDialog } from './PrestationDialog';
import { PayerActeDialog } from './PayerActeDialog';
import { PayerNoteDialog } from './PayerNoteDialog';
import { ReglerDialog } from './ReglerDialog';

function DentsBadges({ dents }: { dents: string | null | undefined }) {
  const list = parseDents(dents);
  if (!list.length) return null;
  return (
    <div className="flex flex-wrap gap-1">
      {list.map((d) => (
        <span
          key={d}
          className="rounded-md bg-teal/15 px-2 py-0.5 text-[11px] font-semibold text-teal-dark border border-teal/20"
        >
          {d}
        </span>
      ))}
    </div>
  );
}



function PrestationRow({
  pres,
  onRegler,
  onEdit,
  onDelete,
  onGenerateNote,
  onCommanderProthese,
  onOpenCommande,
  onQuickStatut,
  onHover,
  selectMode,
  checked,
  onToggle,
}: {
  pres: Prestation;
  onRegler: () => void;
  onEdit: () => void;
  onDelete: () => void;
  onGenerateNote: () => void;
  onCommanderProthese: () => void;
  onOpenCommande?: (orderRef: string) => void;
  onQuickStatut?: (orderId: number, statut: string) => void;
  onMarquerPosee?: (orderId: number) => void;
  onHover?: (dents: string[] | null) => void;
  selectMode?: boolean;
  checked?: boolean;
  onToggle?: () => void;
}) {
  const pct = pres.montant > 0 ? Math.min(100, (pres.montant_regle / pres.montant) * 100) : 0;
  return (
    <div
      className="group flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-lg border border-line/70 bg-white p-3.5 shadow-2xs transition-all hover:border-slate-300 hover:bg-slate-50/70"
      onMouseEnter={() => onHover?.(parseDents(pres.dents))}
      onMouseLeave={() => onHover?.(null)}
      onFocus={() => onHover?.(parseDents(pres.dents))}
      onBlur={() => onHover?.(null)}
    >
      <div className="flex items-start sm:items-center gap-3 min-w-0 flex-1">
        {selectMode && (
          <Checkbox
            className="mt-1 sm:mt-0 shrink-0"
            checked={!!checked}
            onCheckedChange={() => onToggle?.()}
          />
        )}

        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-sm sm:text-base text-ink group-hover:text-navy transition-colors">
              {pres.libelle}
            </span>
            <DentsBadges dents={pres.dents} />
            {pres.prosthetic_orders && pres.prosthetic_orders.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {pres.prosthetic_orders.map((po) => (
                  <DropdownMenu key={po.order_id}>
                    <DropdownMenuTrigger asChild>
                      <Badge
                        variant="outline"
                        className="cursor-pointer bg-purple-50 text-purple-700 border-purple-200 hover:bg-purple-100 transition-colors gap-1 font-medium text-xs"
                      >
                        <span>📦 {po.order_reference}</span>
                        <span className="text-purple-400">·</span>
                        <span>{getProstheticStatusLabel(po.order_status)}</span>
                        {po.prix_prestataire && po.prix_prestataire > 0 ? (
                          <>
                            <span className="text-purple-400">·</span>
                            <span className="font-semibold text-purple-900">{fmtDevise(po.prix_prestataire)}</span>
                          </>
                        ) : null}
                      </Badge>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start" className="w-56">
                      <DropdownMenuLabel className="text-xs font-semibold text-muted uppercase">
                        {po.order_reference} ({getProstheticStatusLabel(po.order_status)})
                        {po.prix_prestataire && po.prix_prestataire > 0 ? ` · ${fmtDevise(po.prix_prestataire)}` : ''}
                      </DropdownMenuLabel>
                      <DropdownMenuItem
                        onClick={(e) => {
                          e.stopPropagation();
                          onOpenCommande?.(po.order_reference || `EMP-${String(po.order_id).padStart(4, '0')}`);
                        }}
                      >
                        <ExternalLink className="size-4 mr-2 text-navy" />
                        Voir dans le carnet de commandes
                      </DropdownMenuItem>

                      <DropdownMenuSeparator />

                      {getNextStatusTransitions(po.order_status, 'complexe').map((opt) => (
                        <DropdownMenuItem
                          key={opt.status}
                          onClick={(e) => {
                            e.stopPropagation();
                            onQuickStatut?.(po.order_id, opt.status);
                          }}
                          className={
                            opt.tone === 'success'
                              ? 'text-emerald-700 font-medium'
                              : opt.tone === 'warning'
                              ? 'text-amber-700 font-medium'
                              : opt.tone === 'purple'
                              ? 'text-indigo-700 font-medium'
                              : opt.tone === 'danger'
                              ? 'text-rose-700 font-medium'
                              : ''
                          }
                        >
                          {opt.iconName === 'PackageCheck' && <PackageCheck className="size-4 mr-2 text-blue-600" />}
                          {opt.iconName === 'CheckCircle2' && <CheckCircle2 className="size-4 mr-2 text-emerald-600" />}
                          {opt.iconName === 'RefreshCw' && <RefreshCw className="size-4 mr-2 text-amber-600" />}
                          {opt.iconName === 'XCircle' && <XCircle className="size-4 mr-2 text-rose-600" />}
                          {opt.actionText}
                        </DropdownMenuItem>
                      ))}
                    </DropdownMenuContent>
                  </DropdownMenu>
                ))}
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
            <span className="inline-flex items-center gap-1 font-medium text-slate-500">
              <Calendar className="size-3 text-slate-400" />
              {pres.date_acte ? isoToFr(pres.date_acte) : 'Sans date'}
            </span>
            {pres.note && <span className="text-slate-400">· {pres.note}</span>}
            {pres.facturable && pres.montant > 0 && pres.montant_regle > 0 && (
              <span className="text-emerald-700 font-medium bg-emerald-50 px-1.5 py-0.5 rounded text-[11px]">
                Réglé {fmtDevise(pres.montant_regle)}
              </span>
            )}
          </div>

          {pres.facturable && pres.montant > 0 && (
            <div className="h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-slate-100 mt-1.5">
              <div
                className={`h-full transition-all duration-300 ${
                  pct >= 100 ? 'bg-emerald-500' : pct > 0 ? 'bg-amber-500' : 'bg-slate-300'
                }`}
                style={{ width: `${pct}%` }}
              />
            </div>
          )}
        </div>
      </div>

      <div className="flex items-center justify-between sm:justify-end gap-4 shrink-0 pt-2 sm:pt-0 border-t sm:border-t-0 border-line/50">
        <div className="text-left sm:text-right">
          <Montant value={pres.montant} bold tone="ink" className="text-base font-bold text-ink block" />
          {pres.facturable && pres.reste > 0 && (
            <div className="text-xs font-semibold text-amber-600">
              reste {fmtDevise(pres.reste)}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {!pres.facturable ? (
            <Badge variant="outline" className="bg-slate-100 text-slate-600 border-slate-200">
              Contrôle
            </Badge>
          ) : pres.reste <= 0 ? (
            <Badge variant="outline" className="bg-emerald-50 text-emerald-700 border-emerald-200 gap-1 font-medium">
              <CheckCircle2 className="size-3 text-emerald-600" /> Réglé
            </Badge>
          ) : pres.montant_regle > 0 ? (
            <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200 gap-1 font-medium">
              <Clock className="size-3 text-amber-600" /> Partiel
            </Badge>
          ) : (
            <Badge variant="outline" className="bg-blue-50 text-blue-700 border-blue-200 font-medium">
              À régler
            </Badge>
          )}

          <RowActions
            actions={[
              pres.facturable &&
                pres.reste > 0 && {
                  key: 'regler',
                  label: 'Régler cet acte',
                  icon: Banknote,
                  onClick: onRegler,
                },
              {
                key: 'commande',
                label: 'Passer commande prothèse',
                icon: PackagePlus,
                onClick: onCommanderProthese,
              },
              {
                key: 'note',
                label: "Générer une note d'honoraires",
                icon: FileText,
                onClick: onGenerateNote,
              },
              { key: 'edit', label: 'Modifier', icon: Pencil, onClick: onEdit },
              {
                key: 'delete',
                label: 'Supprimer',
                icon: Trash2,
                tone: 'danger',
                separatorBefore: true,
                onClick: onDelete,
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
}

export function PlansActesTab({
  patientId,
  denture,
}: {
  patientId: number;
  denture: 'adulte' | 'enfant';
}) {
  const navigate = useNavigate();
  const clinical = useClinical(patientId);
  const delPrestation = useDeletePrestation(patientId);
  const delPlan = useDeletePlan(patientId);
  const delPaiement = useDeletePaiement(patientId);
  const updateStatut = useUpdateCommandeStatut();

  const [planDialog, setPlanDialog] = useState<Plan | 'new' | null>(null);
  const [presDialog, setPresDialog] = useState<{
    target: Prestation | 'new';
    planId?: number | null;
  } | null>(null);
  const [payActe, setPayActe] = useState<Prestation | null>(null);
  const [payNote, setPayNote] = useState<Paiement | null>(null);
  const [cascade, setCascade] = useState(false);
  const [hoverFdis, setHoverFdis] = useState<string[] | null>(null);
  const [selectMode, setSelectMode] = useState(false);
  const [selection, setSelection] = useState<Set<number>>(new Set());
  const [noteIds, setNoteIds] = useState<number[] | null>(null);

  const [commandeDialogOpen, setCommandeDialogOpen] = useState(false);
  const [defaultPrestation, setDefaultPrestation] = useState<{
    id: number;
    libelle: string;
    dents?: string | null;
  } | null>(null);

  function handleCommanderProthese(pres: Prestation) {
    setDefaultPrestation({ id: pres.id, libelle: pres.libelle, dents: pres.dents });
    setCommandeDialogOpen(true);
  }

  function handleOpenCommande(orderRef: string) {
    navigate(`/commandes-empreintes?q=${encodeURIComponent(orderRef)}`);
  }

  function handleQuickStatut(orderId: number, statut: string) {
    updateStatut.mutate(
      { id: orderId, body: { statut } },
      {
        onSuccess: () => toast.success(`Statut de la commande mis à jour : ${getProstheticStatusLabel(statut)}`),
        onError: (err) => toast.error(humanizeError(err)),
      }
    );
  }

  function handleMarquerPosee(orderId: number) {
    updateStatut.mutate(
      { id: orderId, body: { statut: 'posee' } },
      {
        onSuccess: () => toast.success('Commande prothétique marquée comme POSÉE en bouche.'),
        onError: (err) => toast.error(humanizeError(err)),
      }
    );
  }

  function onActesCreated(prestationIds: number[]) {
    if (prestationIds.length === 0) return;
    setNoteIds(prestationIds);
  }

  function toggleSel(id: number) {
    setSelection((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  }

  function exitSelect() {
    setSelectMode(false);
    setSelection(new Set());
  }

  useShortcut([
    {
      keys: 'alt+a',
      description: 'Nouvel acte',
      group: 'Plans & actes',
      enabled: !selectMode,
      handler: () => setPresDialog({ target: 'new' }),
    },
    {
      keys: 'alt+p',
      description: 'Nouveau plan',
      group: 'Plans & actes',
      enabled: !selectMode,
      handler: () => setPlanDialog('new'),
    },
    {
      keys: 'alt+n',
      description: selectMode ? 'Générer la note' : "Note d'honoraires (sélection)",
      group: 'Plans & actes',
      handler: () => (selectMode ? setNoteIds([...selection]) : setSelectMode(true)),
    },
    {
      keys: 'alt+r',
      description: 'Régler le reste dû',
      group: 'Plans & actes',
      enabled: !selectMode && (clinical.data?.total_a_regler ?? 0) > 0,
      handler: () => setCascade(true),
    },
    {
      keys: 'escape',
      description: 'Quitter la sélection',
      group: 'Plans & actes',
      enabled: selectMode,
      handler: exitSelect,
    },
  ]);

  if (clinical.isLoading) return <p className="pt-4 text-sm text-muted">Chargement…</p>;
  if (clinical.isError)
    return <p className="pt-4 text-sm text-red">{humanizeError(clinical.error)}</p>;
  const data = clinical.data!;
  const plans = data.plans.map((g) => g.plan);

  const isolesEngageLabo = (data.isoles as Prestation[]).reduce((acc: number, pres: Prestation) => {
    const sumOrders = pres.prosthetic_orders?.reduce((s: number, po) => s + (po.prix_prestataire || 0), 0) || 0;
    return acc + sumOrders;
  }, 0);

  function removePrestation(pres: Prestation) {
    if (!confirm(`Supprimer l'acte « ${pres.libelle} » ?`)) return;
    delPrestation.mutate(pres.id, {
      onSuccess: () => toast.success('Acte supprimé.'),
      onError: (e) => toast.error(humanizeError(e)),
    });
  }

  function removePlan(plan: Plan) {
    if (!confirm(`Supprimer le plan « ${plan.titre} » ? Ses actes deviennent isolés.`)) return;
    delPlan.mutate(plan.id, {
      onSuccess: () => toast.success('Plan supprimé.'),
      onError: (e) => toast.error(humanizeError(e)),
    });
  }

  return (
    <div className="space-y-5 pt-4">
      {/* En-tête + schéma dentaire */}
      <div className="sticky top-0 z-20 -mt-4 space-y-4 bg-bg pt-4 pb-3">
        {selectMode ? (
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-navy/30 bg-navy/5 p-3 shadow-xs">
            <span className="flex-1 text-sm font-semibold text-navy">
              {selection.size === 0
                ? 'Cochez des actes, ou générez une note sans acte'
                : `${selection.size} acte${selection.size > 1 ? 's' : ''} sélectionné${selection.size > 1 ? 's' : ''}`}
            </span>
            <Tooltip label="Générer la note" shortcut="alt+n">
              <Button onClick={() => setNoteIds([...selection])} className="bg-navy text-white hover:bg-navy/90">
                <FileText className="size-4" />
                {selection.size > 0
                  ? `Générer une note d'honoraires (${selection.size})`
                  : 'Générer une note sans acte'}
              </Button>
            </Tooltip>
            <Tooltip label="Quitter la sélection" shortcut="escape">
              <Button variant="secondary" onClick={exitSelect}>
                <X className="size-4" /> Annuler
              </Button>
            </Tooltip>
          </div>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-bold tracking-tight text-ink">Plans de traitement &amp; actes</h2>
            <div className="flex items-center gap-2">
              <Tooltip label="Mode sélection d'actes pour note" shortcut="alt+n">
                <Button variant="outline" size="sm" onClick={() => setSelectMode(true)} className="gap-1.5">
                  <FileText className="size-4 text-navy" /> Sélectionner actes
                </Button>
              </Tooltip>
            </div>
          </div>
        )}

        {/* Schéma dentaire */}
        <OdontogrammeClinique clinical={data} denture={denture} highlightFdis={hoverFdis ?? []} />
      </div>

      {/* Notes en attente */}
      {data.notes_en_attente.length > 0 && (
        <section className="space-y-3 rounded-xl border border-amber-200 bg-amber-50/50 p-4 shadow-2xs">
          <div className="flex items-center gap-2">
            <Banknote className="size-4 text-amber-600" />
            <h3 className="text-sm font-bold text-amber-900">Notes en attente de règlement</h3>
          </div>
          <div className="space-y-2">
            {data.notes_en_attente.map((n) => {
              const partiel = n.montant_regle > 1e-6;
              return (
                <div
                  key={n.id}
                  className="flex items-center justify-between gap-3 rounded-lg border border-amber-200/80 bg-white p-3 shadow-2xs"
                >
                  <div className="flex-1 text-sm space-y-0.5">
                    <div className="font-semibold text-ink">{n.notes || 'Note d\'honoraires'}</div>
                    <div className="text-xs text-muted flex flex-wrap items-center gap-2">
                      {partiel && (
                        <span className="text-emerald-700 font-medium">
                          Réglé {fmtDevise(n.montant_regle)} / {fmtDevise(n.montant)}
                        </span>
                      )}
                      <span>{n.date_echeance ? `Échéance : ${isoToFr(n.date_echeance)}` : 'Sans échéance'}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <Montant value={n.reste} bold tone="amber" className="text-base font-bold" />
                    <RowActions
                      actions={[
                        {
                          key: 'regler',
                          label: 'Régler',
                          icon: Banknote,
                          onClick: () => setPayNote(n),
                        },
                        !partiel && {
                          key: 'annuler',
                          label: 'Annuler la note',
                          icon: Trash2,
                          tone: 'danger',
                          separatorBefore: true,
                          onClick: () =>
                            delPaiement.mutate(n.id, {
                              onSuccess: () => toast.success('Note annulée.'),
                              onError: (e) => toast.error(humanizeError(e)),
                            }),
                        },
                      ]}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* Actes isolés */}
      <section className="rounded-xl border border-line bg-white shadow-2xs overflow-hidden">
        <div className="flex items-center justify-between bg-slate-50/70 px-4 py-3 border-b border-line">
          <div className="flex items-center gap-2">
            <div className="size-7 rounded-md bg-slate-200/70 flex items-center justify-center text-slate-700">
              <Layers className="size-4" />
            </div>
            <h3 className="font-bold text-sm text-ink">Actes isolés</h3>
            <span className="rounded-full bg-slate-200/60 px-2 py-0.5 text-xs font-semibold text-slate-600">
              {data.isoles.length}
            </span>
            {isolesEngageLabo > 0 && (
              <div className="flex items-center gap-1.5 bg-purple-50/80 border border-purple-200/60 px-2.5 py-1 rounded-md text-purple-900 text-xs shadow-2xs" title="Prix engagé avec le fournisseur / laboratoire pour les actes isolés">
                <span className="font-medium opacity-80">Engagé labo:</span>
                <span className="font-bold">{fmtDevise(isolesEngageLabo)}</span>
              </div>
            )}
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPresDialog({ target: 'new', planId: null })}
            className="gap-1 text-xs font-medium"
          >
            <Plus className="size-3.5" /> Ajouter un acte
          </Button>
        </div>

        <div className="p-3 space-y-2">
          {data.isoles.length === 0 ? (
            <p className="p-4 text-center text-sm text-muted">Aucun acte isolé enregistré.</p>
          ) : (
            data.isoles.map((pres) => (
              <PrestationRow
                key={pres.id}
                pres={pres}
                onRegler={() => setPayActe(pres)}
                onEdit={() => setPresDialog({ target: pres })}
                onDelete={() => removePrestation(pres)}
                onGenerateNote={() => setNoteIds([pres.id])}
                onCommanderProthese={() => handleCommanderProthese(pres)}
                onOpenCommande={handleOpenCommande}
                onQuickStatut={handleQuickStatut}
                onMarquerPosee={handleMarquerPosee}
                onHover={setHoverFdis}
                selectMode={selectMode}
                checked={selection.has(pres.id)}
                onToggle={() => toggleSel(pres.id)}
              />
            ))
          )}
        </div>
      </section>

      {/* Plans de traitement */}
      {data.plans.map((g) => {
        const t = g.totaux;
        const pct = t.du > 0 ? Math.min(100, (t.encaisse / t.du) * 100) : 0;
        const totalEngageLabo = (g.prestations as Prestation[]).reduce((acc: number, pres: Prestation) => {
          const sumOrders = pres.prosthetic_orders?.reduce((s: number, po) => s + (po.prix_prestataire || 0), 0) || 0;
          return acc + sumOrders;
        }, 0);

        return (
          <section
            key={g.plan.id}
            className="rounded-xl border border-line bg-white shadow-2xs overflow-hidden"
          >
            <div className="bg-slate-50/80 px-4 py-3.5 border-b border-line flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="size-8 rounded-lg bg-navy/10 flex items-center justify-center text-navy shrink-0">
                  <FolderKanban className="size-4" />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-base text-ink truncate">{g.plan.titre}</h3>
                    <span className="rounded-full bg-slate-200/70 px-2 py-0.5 text-xs font-semibold text-slate-700 shrink-0">
                      {g.prestations.length} acte{g.prestations.length > 1 ? 's' : ''}
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-3 text-xs">
                <div className="flex items-center gap-1.5 bg-white border border-line px-2.5 py-1 rounded-md shadow-2xs">
                  <span className="text-muted font-medium">Dû:</span>
                  <span className="font-bold text-ink">{fmtDevise(t.du)}</span>
                </div>
                <div className="flex items-center gap-1.5 bg-emerald-50/80 border border-emerald-200/60 px-2.5 py-1 rounded-md text-emerald-800">
                  <span className="font-medium opacity-80">Encaissé:</span>
                  <span className="font-bold">{fmtDevise(t.encaisse)}</span>
                </div>
                <div className="flex items-center gap-1.5 bg-amber-50/80 border border-amber-200/60 px-2.5 py-1 rounded-md text-amber-900">
                  <span className="font-medium opacity-80">Reste:</span>
                  <span className="font-bold">{fmtDevise(t.reste)}</span>
                </div>
                {totalEngageLabo > 0 && (
                  <div className="flex items-center gap-1.5 bg-purple-50/80 border border-purple-200/60 px-2.5 py-1 rounded-md text-purple-900" title="Prix engagé avec le fournisseur / laboratoire pour ce plan">
                    <span className="font-medium opacity-80">Engagé labo:</span>
                    <span className="font-bold">{fmtDevise(totalEngageLabo)}</span>
                  </div>
                )}

                <div className="flex items-center gap-1 ml-auto sm:ml-0">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPresDialog({ target: 'new', planId: g.plan.id })}
                    className="gap-1 text-xs font-medium"
                  >
                    <Plus className="size-3.5" /> Acte
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-8"
                    title="Modifier le plan"
                    onClick={() => setPlanDialog(g.plan)}
                  >
                    <Pencil className="size-3.5 text-slate-600" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-8"
                    title="Supprimer le plan"
                    onClick={() => removePlan(g.plan)}
                  >
                    <Trash2 className="size-3.5 text-red-600" />
                  </Button>
                </div>
              </div>
            </div>

            {/* Barre de progression globale du plan */}
            <div className="h-1.5 w-full bg-slate-100 overflow-hidden">
              <div
                className="h-full bg-emerald-500 transition-all duration-300"
                style={{ width: `${pct}%` }}
              />
            </div>

            {/* Liste des prestations du plan */}
            <div className="p-3 space-y-2 bg-slate-50/20">
              {g.prestations.length === 0 ? (
                <p className="p-4 text-center text-sm text-muted">Aucun acte dans ce plan.</p>
              ) : (
                g.prestations.map((pres) => (
                  <PrestationRow
                    key={pres.id}
                    pres={pres}
                    onRegler={() => setPayActe(pres)}
                    onEdit={() => setPresDialog({ target: pres })}
                    onDelete={() => removePrestation(pres)}
                    onGenerateNote={() => setNoteIds([pres.id])}
                    onCommanderProthese={() => handleCommanderProthese(pres)}
                    onOpenCommande={handleOpenCommande}
                    onQuickStatut={handleQuickStatut}
                    onMarquerPosee={handleMarquerPosee}
                    onHover={setHoverFdis}
                    selectMode={selectMode}
                    checked={selection.has(pres.id)}
                    onToggle={() => toggleSel(pres.id)}
                  />
                ))
              )}
            </div>
          </section>
        );
      })}

      <PlanDialog
        patientId={patientId}
        target={planDialog}
        defaultDenture={denture}
        onCreated={onActesCreated}
        onClose={() => setPlanDialog(null)}
      />
      <PrestationDialog
        patientId={patientId}
        target={presDialog?.target ?? null}
        presetPlanId={presDialog?.planId}
        plans={plans}
        defaultDenture={denture}
        onCreated={onActesCreated}
        onClose={() => setPresDialog(null)}
      />
      <PayerActeDialog
        patientId={patientId}
        prestation={payActe}
        onClose={() => setPayActe(null)}
      />
      <PayerNoteDialog patientId={patientId} paiement={payNote} onClose={() => setPayNote(null)} />
      <ReglerDialog patientId={patientId} open={cascade} onClose={() => setCascade(false)} />

      <CommandeDialog
        open={commandeDialogOpen}
        onOpenChange={(op) => {
          setCommandeDialogOpen(op);
          if (!op) {
            setDefaultPrestation(null);
          }
        }}
        defaultPatientId={patientId}
        defaultPrestation={defaultPrestation}
      />

      {/* Note d'honoraires depuis la sélection d'actes (multi-sélection ou menu ⋮).
          Monté en permanence (comme les autres dialogues), `open` togglé : fermer via
          open=false laisse Radix nettoyer son overlay (pas de remontage brutal qui
          bloquerait l'UI). La ré-application de la pré-sélection passe par l'effet
          `[open, form.data]` du dialogue. */}
      <GenerateDialog
        patientId={patientId}
        open={noteIds !== null}
        mode="note"
        defaultDenture={denture}
        initialSelection={noteIds ?? undefined}
        onClose={() => {
          setNoteIds(null);
          exitSelect();
        }}
      />
    </div>
  );
}
