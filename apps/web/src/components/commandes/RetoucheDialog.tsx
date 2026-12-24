import { useState, useEffect } from 'react';
import { useUpdateCommandeStatut } from '@/hooks/commandesEmpreintes';
import type { CommandeEmpreinte } from '@/api/types';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
  SheetBody,
  SheetFooter,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Loader2, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import { humanizeError } from '@/lib/errors';

export function RetoucheDialog({
  commande,
  open,
  onOpenChange,
}: {
  commande: CommandeEmpreinte | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const updateStatut = useUpdateCommandeStatut();
  const [motif, setMotif] = useState('');
  const [delaiJours, setDelaiJours] = useState(4);

  useEffect(() => {
    if (commande) {
      setMotif(commande.motif_retouche || '');
      setDelaiJours(4);
    }
  }, [commande]);

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!commande || !commande.id) return;
    if (!motif.trim()) {
      toast.error('Veuillez indiquer le motif de la retouche.');
      return;
    }

    updateStatut.mutate(
      {
        id: commande.id,
        body: {
          statut: 'en_retouche',
          motif_retouche: motif.trim(),
          delai_retouche_jours: delaiJours,
        },
      },
      {
        onSuccess: () => {
          toast.success('Commande enregistrée en retouche.');
          onOpenChange(false);
        },
        onError: (err) => toast.error(humanizeError(err)),
      }
    );
  }

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="sm:max-w-md flex flex-col p-0">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <RefreshCw className="size-5 text-amber-600" />
            Signalement de Retouche / Réfection
          </SheetTitle>
          <SheetDescription>
            Indiquez le motif de la retouche et le délai supplémentaire estimé par le laboratoire.
          </SheetDescription>
        </SheetHeader>

        <form onSubmit={onSubmit} className="flex flex-col flex-1 min-h-0">
          <SheetBody className="space-y-4 py-4">
            <div className="space-y-1.5">
              <Label htmlFor="retouche-motif">Motif de la retouche *</Label>
              <Textarea
                id="retouche-motif"
                rows={3}
                placeholder="Ex: Ajuster la teinte A2 vers A3, retouche d'occlusion sur la 16..."
                value={motif}
                onChange={(e) => setMotif(e.target.value)}
                required
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="retouche-delai">Délai laboratoire supplémentaire (jours)</Label>
              <Input
                id="retouche-delai"
                type="number"
                min={1}
                max={60}
                value={delaiJours}
                onChange={(e) => setDelaiJours(parseInt(e.target.value, 10) || 1)}
              />
            </div>
          </SheetBody>

          <SheetFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Annuler
            </Button>
            <Button type="submit" className="bg-amber-600 hover:bg-amber-700 text-white" disabled={updateStatut.isPending}>
              {updateStatut.isPending && <Loader2 className="size-4 animate-spin mr-1" />}
              Valider la retouche
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}

