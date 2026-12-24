import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  useCommandesEmpreintes,
  useUpdateCommandeStatut,
  useDeleteCommandeEmpreinte,
} from '@/hooks/commandesEmpreintes';
import type { CommandeEmpreinte } from '@/api/types';
import { CommandeDialog } from '@/components/commandes/CommandeDialog';
import { RetoucheDialog } from '@/components/commandes/RetoucheDialog';
import { CommandeTimeline } from '@/components/commandes/CommandeTimeline';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { ExternalLink, MoreVertical, CheckCircle2, RefreshCw, Edit, Trash2, ChevronDown, ChevronUp, PackageCheck, XCircle } from 'lucide-react';
import { getNextStatusTransitions, type ProstheticOrderStatus } from '@/lib/prostheticStateMachine';
import { formatEuro, getProstheticStatusLabel } from '@/lib/format';
import { toast } from 'sonner';
import { humanizeError } from '@/lib/errors';

export function EmpreintesTab({ patientId }: { patientId: number }) {
  const { data, isLoading } = useCommandesEmpreintes({ patient_id: patientId });
  const commandes = data?.items || [];

  const [expandedIds, setExpandedIds] = useState<number[]>([]);
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [commandeToEdit, setCommandeToEdit] = useState<CommandeEmpreinte | null>(null);

  const [retoucheCommande, setRetoucheCommande] = useState<CommandeEmpreinte | null>(null);
  const [isRetoucheOpen, setIsRetoucheOpen] = useState(false);

  function toggleExpand(id: number) {
    setExpandedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  const updateStatut = useUpdateCommandeStatut();
  const deleteCommande = useDeleteCommandeEmpreinte();

  function handleQuickStatut(id: number, targetStatut: ProstheticOrderStatus) {
    updateStatut.mutate(
      { id, body: { statut: targetStatut } },
      {
        onSuccess: () => toast.success(`Statut mis à jour : ${getProstheticStatusLabel(targetStatut)}`),
        onError: (err) => toast.error(humanizeError(err)),
      }
    );
  }

  function handleDelete(id: number) {
    if (!window.confirm('Voulez-vous vraiment supprimer cette commande ?')) return;
    deleteCommande.mutate(id, {
      onSuccess: () => toast.success('Commande supprimée.'),
      onError: (err) => toast.error(humanizeError(err)),
    });
  }

  function getStatutBadge(c: CommandeEmpreinte) {
    switch (c.statut) {
      case 'ordered':
      case 'commandee':
        return <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200">En cours labo</Badge>;
      case 'armature_delivered':
        return <Badge variant="outline" className="bg-blue-50 text-blue-700 border-blue-200">Armature livrée</Badge>;
      case 'armature_fitted':
      case 'essayage_armature':
        return <Badge variant="outline" className="bg-blue-100 text-blue-800 border-blue-300">Armature essayée</Badge>;
      case 'biscuit_delivered':
        return <Badge variant="outline" className="bg-indigo-50 text-indigo-700 border-indigo-200">Biscuit livré</Badge>;
      case 'biscuit_fitted':
      case 'essayage_biscuit':
        return <Badge variant="outline" className="bg-indigo-100 text-indigo-800 border-indigo-300">Biscuit essayé</Badge>;
      case 'in_retouch':
      case 'en_retouche':
        return <Badge variant="outline" className="bg-rose-50 text-rose-700 border-rose-200">En Retouche</Badge>;
      case 'delivered':
      case 'livree':
        return <Badge variant="outline" className="bg-emerald-50 text-emerald-700 border-emerald-200">Prothèse livrée</Badge>;
      case 'fitted':
      case 'posee':
        return <Badge variant="outline" className="bg-emerald-700 text-white border-transparent">Posée</Badge>;
      case 'cancelled':
      case 'annulee':
        return <Badge variant="outline" className="bg-gray-100 text-gray-600 border-gray-200">Annulée</Badge>;
      default:
        return <Badge variant="outline">{c.statut}</Badge>;
    }
  }

  return (
    <div className="space-y-4">

      <div className="overflow-x-auto rounded-md border border-line bg-white">
        <table className="w-full text-sm text-left">
          <thead className="bg-bg/60 text-xs text-muted uppercase border-b border-line">
            <tr>
              <th className="p-3">Nature du travail & Dents</th>
              <th className="p-3">Laboratoire</th>
              <th className="p-3">Statut & Workflow</th>
              <th className="p-3">Dates (Empreinte / Est. / Réelle)</th>
              <th className="p-3 text-right">Prix Labo</th>
              <th className="p-3 text-center">3Shape</th>
              <th className="p-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {isLoading ? (
              <tr>
                <td colSpan={7} className="p-6 text-center text-muted">
                  Chargement...
                </td>
              </tr>
            ) : commandes.length === 0 ? (
              <tr>
                <td colSpan={7} className="p-6 text-center text-muted">
                  Aucune commande prothétique enregistrée pour ce patient.
                </td>
              </tr>
            ) : (
              commandes.map((c) => {
                const isExpanded = expandedIds.includes(c.id);
                return (
                  <React.Fragment key={c.id}>
                    <tr className="hover:bg-bg/40">
                      <td className="p-3">
                        <div className="font-semibold text-ink">{c.nature_travail}</div>
                        {c.dents && <div className="text-xs text-muted">Dents: {c.dents}</div>}
                        {c.teinte && <div className="text-xs text-muted">Teinte: {c.teinte}</div>}
                      </td>
                      <td className="p-3">
                        <NavLink
                          to={`/prestataires/${c.prestataire_id}`}
                          className="font-medium text-navy hover:underline hover:text-navy/80 inline-flex items-center gap-1"
                          title="Voir la fiche du prestataire"
                        >
                          {c.prestataire_nom}
                        </NavLink>
                      </td>
                      <td className="p-3 space-y-1">
                        <div>{getStatutBadge(c)}</div>
                        {c.motif_retouche && (
                          <div className="text-xs text-rose-600 font-medium">
                            Retouche: {c.motif_retouche}
                          </div>
                        )}
                      </td>
                      <td className="p-3 text-xs">
                        <CommandeTimeline commande={c} compact />
                        <button
                          type="button"
                          onClick={() => toggleExpand(c.id)}
                          className="mt-1 text-[11px] text-navy font-medium hover:underline inline-flex items-center gap-0.5"
                        >
                          {isExpanded ? (
                            <>
                              <ChevronUp className="size-3" /> Masquer l'historique
                            </>
                          ) : (
                            <>
                              <ChevronDown className="size-3" /> Voir historique complet
                            </>
                          )}
                        </button>
                      </td>
                      <td className="p-3 text-right font-medium text-ink">
                        {c.prix_prestataire > 0 ? formatEuro(c.prix_prestataire) : '-'}
                      </td>
                      <td className="p-3 text-center">
                        {c.lien_3shape ? (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              const href = c.lien_3shape!.startsWith('http') ? c.lien_3shape! : `https://${c.lien_3shape!}`;
                              window.open(href, '_blank', 'noopener,noreferrer');
                            }}
                            className="text-xs gap-1 text-blue-600 border-blue-200 hover:bg-blue-50"
                          >
                            <ExternalLink className="size-3.5" />
                            3Shape
                          </Button>
                        ) : (
                          <span className="text-xs text-muted/50">-</span>
                        )}
                      </td>
                      <td className="p-3 text-right">
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="sm" className="size-8 p-0">
                              <MoreVertical className="size-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" className="w-56">
                            <DropdownMenuLabel className="text-xs font-semibold text-muted uppercase">Transitions d'avancement</DropdownMenuLabel>
                            {getNextStatusTransitions(c.statut, c.type_workflow).map((opt) => (
                              <DropdownMenuItem
                                key={opt.status}
                                onClick={() => {
                                  if (opt.status === 'in_retouch') {
                                    setRetoucheCommande(c);
                                    setIsRetoucheOpen(true);
                                  } else {
                                    handleQuickStatut(c.id, opt.status);
                                  }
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

                            <DropdownMenuSeparator />

                            <DropdownMenuItem
                              onClick={() => {
                                setCommandeToEdit(c);
                                setIsCreateOpen(true);
                              }}
                            >
                              <Edit className="size-4 mr-2" />
                              Modifier
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleDelete(c.id)}
                              className="text-rose-600"
                            >
                              <Trash2 className="size-4 mr-2" />
                              Supprimer
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </td>
                    </tr>
                    {isExpanded && (
                      <tr className="bg-bg/20">
                        <td colSpan={7} className="p-3">
                          <CommandeTimeline commande={c} />
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      <CommandeDialog
        open={isCreateOpen}
        onOpenChange={setIsCreateOpen}
        commandeToEdit={commandeToEdit}
        defaultPatientId={patientId}
      />

      <RetoucheDialog
        open={isRetoucheOpen}
        onOpenChange={setIsRetoucheOpen}
        commande={retoucheCommande}
      />
    </div>
  );
}
