import { useEffect, useState } from 'react';
import { NavLink, useSearchParams } from 'react-router-dom';
import {
  useCommandesEmpreintes,
  useUpdateCommandeStatut,
  useBulkUpdateStatut,
  useDeleteCommandeEmpreinte,
} from '@/hooks/commandesEmpreintes';
import { useAllPrestataires } from '@/hooks/prestataires';
import type { CommandeEmpreinte } from '@/api/types';
import { LabStatsCards } from '@/components/commandes/LabStatsCards';
import { CommandeDialog } from '@/components/commandes/CommandeDialog';
import { RetoucheDialog } from '@/components/commandes/RetoucheDialog';
import { CommandeTimeline } from '@/components/commandes/CommandeTimeline';
import { DatePicker } from '@/components/common/DatePicker';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Card, CardContent } from '@/components/ui/card';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import {
  Plus,
  Search,
  ExternalLink,
  MoreVertical,
  CheckCircle2,
  RefreshCw,
  Edit,
  Trash2,
  PackageCheck,
  Calendar,
  Package,
  Award,
  XCircle,
} from 'lucide-react';
import {
  getNextStatusTransitions,
  normalizeProstheticStatus,
  type ProstheticOrderStatus,
} from '@/lib/prostheticStateMachine';
import { formatEuro, getProstheticStatusLabel } from '@/lib/format';
import { toast } from 'sonner';
import { humanizeError } from '@/lib/errors';

export function CommandesEmpreintes() {
  const [searchParams] = useSearchParams();
  const [q, setQ] = useState(searchParams.get('q') || '');
  const [prestataireId, setPrestataireId] = useState<string>('all');
  const [statut, setStatut] = useState<string>('all');
  const [dateDebut, setDateDebut] = useState('');
  const [dateFin, setDateFin] = useState('');

  useEffect(() => {
    const query = searchParams.get('q');
    if (query !== null) {
      setQ(query);
    }
  }, [searchParams]);

  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [commandeToEdit, setCommandeToEdit] = useState<CommandeEmpreinte | null>(null);

  const [retoucheCommande, setRetoucheCommande] = useState<CommandeEmpreinte | null>(null);
  const [isRetoucheOpen, setIsRetoucheOpen] = useState(false);

  const { data: prestatairesData } = useAllPrestataires('prothesiste');
  const prestataires = prestatairesData?.items || [];

  const filters = {
    q: q || undefined,
    prestataire_id: prestataireId !== 'all' ? Number(prestataireId) : undefined,
    statut: statut !== 'all' ? statut : undefined,
    date_debut: dateDebut || undefined,
    date_fin: dateFin || undefined,
  };

  const { data, isLoading } = useCommandesEmpreintes(filters);
  const commandes = data?.items || [];

  const updateStatut = useUpdateCommandeStatut();
  const bulkStatut = useBulkUpdateStatut();
  const deleteCommande = useDeleteCommandeEmpreinte();

  function isOrderSelectableForDelivery(c: CommandeEmpreinte): boolean {
    const norm = normalizeProstheticStatus(c.statut);
    const allowed = getNextStatusTransitions(norm, c.type_workflow);
    return allowed.some((opt) => opt.status === 'delivered' || opt.status === 'armature_delivered' || opt.status === 'biscuit_delivered');
  }

  const eligibleCommandes = commandes.filter(isOrderSelectableForDelivery);

  function toggleSelectAll() {
    if (eligibleCommandes.length > 0 && selectedIds.length === eligibleCommandes.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(eligibleCommandes.map((c) => c.id));
    }
  }

  function toggleSelectOne(id: number) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  }

  function handleBulkLivrer() {
    if (selectedIds.length === 0) return;
    bulkStatut.mutate(
      { ids: selectedIds, statut: 'delivered' },
      {
        onSuccess: (res) => {
          toast.success(`${res.count} commande(s) réceptionnée(s) et avancée(s) selon leur étape labo.`);
          setSelectedIds([]);
        },
        onError: (err) => toast.error(humanizeError(err)),
      }
    );
  }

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
        return <Badge variant="outline" className="bg-rose-50 text-rose-700 border-rose-200">En Retouche Labo</Badge>;
      case 'delivered':
      case 'livree':
        return <Badge variant="outline" className="bg-emerald-50 text-emerald-700 border-emerald-200">Prothèse livrée</Badge>;
      case 'fitted':
      case 'posee':
        return <Badge variant="outline" className="bg-emerald-700 text-white border-transparent">Posée en bouche</Badge>;
      case 'cancelled':
      case 'annulee':
        return <Badge variant="outline" className="bg-gray-100 text-gray-600 border-gray-200">Annulée</Badge>;
      default:
        return <Badge variant="outline">{c.statut}</Badge>;
    }
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">
            Gestion des Commandes Prothétiques & Empreintes
          </h1>
          <p className="text-sm text-muted mt-1">
            Suivez les fabrications, essayages, retouches, livraisons et la performance de vos laboratoires.
          </p>
        </div>
        <Button
          onClick={() => {
            setCommandeToEdit(null);
            setIsCreateOpen(true);
          }}
          className="bg-navy hover:bg-navy/90 text-white gap-2"
        >
          <Plus className="size-4" />
          Nouvelle Commande
        </Button>
      </div>

      <Tabs defaultValue="commandes" className="flex flex-col gap-4">
        <TabsList>
          <TabsTrigger value="commandes" className="gap-2">
            <Package className="size-4" />
            Carnet de commandes ({commandes.length})
          </TabsTrigger>
          <TabsTrigger value="prestataires" className="gap-2">
            <Award className="size-4" />
            Notation & Statistiques Prestataires
          </TabsTrigger>
        </TabsList>

        <TabsContent value="commandes" className="mt-0">
          <Card className="border-line bg-white shadow-xs">
            <CardContent className="p-4 space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="absolute left-3 top-2.5 size-4 text-muted" />
              <Input
                placeholder="Rechercher patient, travail, labo..."
                value={q}
                onChange={(e) => setQ(e.target.value)}
                className="pl-9"
              />
            </div>

            <div className="w-[180px]">
              <Select value={prestataireId} onValueChange={setPrestataireId}>
                <SelectTrigger>
                  <SelectValue placeholder="Laboratoire" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tous les laboratoires</SelectItem>
                  {prestataires.map((pr) => (
                    <SelectItem key={pr.id} value={String(pr.id)}>
                      {pr.nom}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="w-[180px]">
              <Select value={statut} onValueChange={setStatut}>
                <SelectTrigger>
                  <SelectValue placeholder="Statut" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tous les statuts</SelectItem>
                  <SelectItem value="ordered">En cours labo</SelectItem>
                  <SelectItem value="armature_delivered">Armature livrée</SelectItem>
                  <SelectItem value="armature_fitted">Armature essayée</SelectItem>
                  <SelectItem value="biscuit_delivered">Biscuit livré</SelectItem>
                  <SelectItem value="biscuit_fitted">Biscuit essayé</SelectItem>
                  <SelectItem value="in_retouch">En retouche</SelectItem>
                  <SelectItem value="delivered">Prothèse livrée</SelectItem>
                  <SelectItem value="fitted">Prothèse posée</SelectItem>
                  <SelectItem value="cancelled">Annulée</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="flex items-center gap-2 text-xs">
              <Calendar className="size-3.5 text-muted" />
              <DatePicker
                value={dateDebut}
                onChange={setDateDebut}
                placeholder="Date début"
              />
              <span className="text-muted">à</span>
              <DatePicker
                value={dateFin}
                onChange={setDateFin}
                placeholder="Date fin"
              />
            </div>

            {(q || prestataireId !== 'all' || statut !== 'all' || dateDebut || dateFin) && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setQ('');
                  setPrestataireId('all');
                  setStatut('all');
                  setDateDebut('');
                  setDateFin('');
                }}
                className="text-xs text-muted hover:text-ink"
              >
                Réinitialiser les filtres
              </Button>
            )}
          </div>

          {selectedIds.length > 0 && (
            <div className="flex items-center justify-between p-3 rounded-lg bg-navy/5 border border-navy/20 animate-in fade-in">
              <span className="text-sm font-medium text-navy">
                {selectedIds.length} commande(s) sélectionnée(s)
              </span>
              <Button
                size="sm"
                onClick={handleBulkLivrer}
                disabled={bulkStatut.isPending}
                className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs gap-1.5"
              >
                <PackageCheck className="size-4" />
                Marquer sélection comme LIVRÉE
              </Button>
            </div>
          )}

          <div className="overflow-x-auto rounded-md border border-line">
            <table className="w-full text-sm text-left">
              <thead className="bg-bg/60 text-xs text-muted uppercase border-b border-line">
                <tr>
                  <th className="p-3 w-10 text-center">
                    <Checkbox
                      checked={eligibleCommandes.length > 0 && selectedIds.length === eligibleCommandes.length}
                      disabled={eligibleCommandes.length === 0}
                      onCheckedChange={toggleSelectAll}
                      title={eligibleCommandes.length === 0 ? 'Aucune commande éligible à une livraison' : 'Sélectionner toutes les commandes éligibles'}
                    />
                  </th>
                  <th className="p-3">Patient</th>
                  <th className="p-3">Laboratoire</th>
                  <th className="p-3">Nature & Dents</th>
                  <th className="p-3">Statut & Workflow</th>
                  <th className="p-3">Dates (Empreinte / Est. / Réelle)</th>
                  <th className="p-3 text-right">Prix Labo</th>
                  <th className="p-3 text-center">3Shape</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line bg-white">
                {isLoading ? (
                  <tr>
                    <td colSpan={9} className="p-8 text-center text-muted">
                      Chargement des commandes...
                    </td>
                  </tr>
                ) : commandes.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="p-8 text-center text-muted">
                      Aucune commande d'empreinte trouvée.
                    </td>
                  </tr>
                ) : (
                  commandes.map((c) => {
                    const isSelected = selectedIds.includes(c.id);
                    const selectable = isOrderSelectableForDelivery(c);
                    return (
                      <tr key={c.id} className={isSelected ? 'bg-navy/5' : 'hover:bg-bg/40'}>
                        <td className="p-3 text-center">
                          <Checkbox
                            checked={isSelected}
                            disabled={!selectable}
                            onCheckedChange={() => selectable && toggleSelectOne(c.id)}
                            title={!selectable ? 'Cette commande est déjà livrée ou posée (aucune livraison labo en attente).' : undefined}
                          />
                        </td>
                        <td className="p-3">
                          {c.reference && (
                            <span className="block font-mono text-[10px] text-navy font-semibold bg-navy/10 border border-navy/20 px-1.5 py-0.5 rounded w-fit mb-1">
                              {c.reference}
                            </span>
                          )}
                          <NavLink
                            to={`/patients/${c.patient_id}`}
                            className="font-semibold text-ink hover:text-navy hover:underline"
                          >
                            {c.patient_nom?.toUpperCase()} {c.patient_prenom}
                          </NavLink>
                        </td>
                        <td className="p-3">
                          <NavLink
                            to={`/prestataires/${c.prestataire_id}`}
                            className="font-medium text-navy hover:underline hover:text-navy/80"
                            title="Voir la fiche du prestataire"
                          >
                            {c.prestataire_nom}
                          </NavLink>
                        </td>
                        <td className="p-3">
                          <div className="font-medium text-ink">{c.nature_travail}</div>
                          {c.dents && (
                            <div className="text-xs text-muted">Dents: {c.dents}</div>
                          )}
                          {c.teinte && (
                            <div className="text-xs text-muted">Teinte: {c.teinte}</div>
                          )}
                        </td>
                        <td className="p-3 space-y-1">
                          <div>{getStatutBadge(c)}</div>
                          {c.motif_retouche && (
                            <div className="text-xs text-rose-600 font-medium">
                              Motif retouche: {c.motif_retouche}
                            </div>
                          )}
                        </td>
                        <td className="p-3 text-xs">
                          <CommandeTimeline commande={c} compact />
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
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
        </TabsContent>

        <TabsContent value="prestataires" className="mt-0">
          <LabStatsCards />
        </TabsContent>
      </Tabs>

      <CommandeDialog
        open={isCreateOpen}
        onOpenChange={setIsCreateOpen}
        commandeToEdit={commandeToEdit}
      />

      <RetoucheDialog
        open={isRetoucheOpen}
        onOpenChange={setIsRetoucheOpen}
        commande={retoucheCommande}
      />
    </div>
  );
}

