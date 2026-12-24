import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Sheet,
  SheetBody,
  SheetContent,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { humanizeError } from '@/lib/errors';
import { useCreatePrestataire, useUpdatePrestataire } from '@/hooks/prestataires';
import type { Prestataire } from '@/api/types';
import { Combobox } from '@/components/common/Combobox';
import { PRESTATAIRE_TYPE_OPTIONS } from '@/lib/prestataires';

export function PrestataireFormDialog({
  target,
  onClose,
  onCreated,
}: {
  target: Prestataire | 'new' | null;
  onClose: () => void;
  onCreated?: (p: Prestataire) => void;
}) {
  const create = useCreatePrestataire();
  const update = useUpdatePrestataire();
  const isEdit = target && target !== 'new';

  const [form, setForm] = useState({
    nom: '',
    contact_firstname: '',
    contact_lastname: '',
    type: '',
    email: '',
    telephone: '',
    adresse: '',
    notes: '',
  });
  const [error, setError] = useState('');
  const [confirmDup, setConfirmDup] = useState(false);

  useEffect(() => {
    if (target === 'new') {
      setForm({
        nom: '',
        contact_firstname: '',
        contact_lastname: '',
        type: '',
        email: '',
        telephone: '',
        adresse: '',
        notes: '',
      });
    } else if (target) {
      setForm({
        nom: target.nom,
        contact_firstname: target.contact_firstname ?? '',
        contact_lastname: target.contact_lastname ?? '',
        type: target.type ?? '',
        email: target.email ?? '',
        telephone: target.telephone ?? '',
        adresse: target.adresse ?? '',
        notes: target.notes ?? '',
      });
    }
    setError('');
    setConfirmDup(false);
  }, [target]);

  const set = (k: keyof typeof form) => (v: string) => setForm((f) => ({ ...f, [k]: v }));

  function submit() {
    if (!form.nom.trim()) return setError('La raison sociale est obligatoire.');
    const body = {
      nom: form.nom.trim(),
      contact_firstname: form.contact_firstname.trim() || null,
      contact_lastname: form.contact_lastname.trim() || null,
      type: form.type || null,
      email: form.email.trim() || null,
      telephone: form.telephone.trim() || null,
      adresse: form.adresse.trim() || null,
      notes: form.notes.trim() || null,
      force: confirmDup,
    };
    const done = {
      onSuccess: (p: Prestataire) => {
        toast.success(isEdit ? 'Prestataire mis à jour.' : 'Prestataire créé.');
        onCreated?.(p);
        onClose();
      },
      onError: (e: unknown) => {
        const code = (e as { error?: { code?: string } })?.error?.code;
        if (code === 'DUPLICATE_PRESTATAIRE') {
          setConfirmDup(true);
          setError(humanizeError(e) + ' Cliquez à nouveau pour créer quand même.');
        } else {
          setError(humanizeError(e));
        }
      },
    };
    if (isEdit) update.mutate({ id: target.id, body }, done);
    else create.mutate(body, done);
  }

  return (
    <Sheet open={!!target} onOpenChange={(o) => !o && onClose()}>
      <SheetContent>
        <form
          className="flex h-full flex-col"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          <SheetHeader>
            <SheetTitle>{isEdit ? 'Modifier le prestataire' : 'Nouveau prestataire'}</SheetTitle>
          </SheetHeader>
          <SheetBody className="space-y-3">
            <div className="space-y-2">
              <Label htmlFor="p-nom">Raison sociale</Label>
              <Input
                id="p-nom"
                autoFocus
                placeholder="ex: Laboratoire Dentaire Apex"
                value={form.nom}
                onChange={(e) => set('nom')(e.target.value)}
              />
            </div>
            {isEdit && target?.prenom && (
              <div className="rounded-md border border-amber-200 bg-amber-50/80 p-2.5 space-y-1.5">
                <div className="text-xs font-medium text-amber-900 flex items-center justify-between">
                  <span>Ancien prénom (donnée historique à migrer)</span>
                  <span className="text-[10px] text-amber-700">Copiez dans les champs ci-dessous</span>
                </div>
                <Input
                  readOnly
                  value={target.prenom}
                  className="bg-white text-xs text-ink font-mono border-amber-300 select-all"
                />
              </div>
            )}
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-2">
                <Label htmlFor="p-contact-firstname">Prénom du contact</Label>
                <Input
                  id="p-contact-firstname"
                  placeholder="ex: Jean"
                  value={form.contact_firstname}
                  onChange={(e) => set('contact_firstname')(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="p-contact-lastname">Nom du contact</Label>
                <Input
                  id="p-contact-lastname"
                  placeholder="ex: Dupont"
                  value={form.contact_lastname}
                  onChange={(e) => set('contact_lastname')(e.target.value)}
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="p-type">Type / Activité du prestataire</Label>
              <Combobox
                id="p-type"
                options={PRESTATAIRE_TYPE_OPTIONS}
                value={form.type}
                onChange={(val) => set('type')(val)}
                placeholder="Sélectionner ou rechercher un type..."
                searchPlaceholder="Rechercher (ex: prothésiste, implant, maintenance, DASRI...)"
                allowClear
                creatable
                createLabel={(q) => `Utiliser le type « ${q} »`}
                className="w-full justify-between font-normal"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-2">
                <Label htmlFor="p-email">Email</Label>
                <Input
                  id="p-email"
                  value={form.email}
                  onChange={(e) => set('email')(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="p-tel">Téléphone</Label>
                <Input
                  id="p-tel"
                  value={form.telephone}
                  onChange={(e) => set('telephone')(e.target.value)}
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="p-adresse">Adresse</Label>
              <Textarea
                id="p-adresse"
                rows={2}
                value={form.adresse}
                onChange={(e) => set('adresse')(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="p-notes">Notes</Label>
              <Textarea
                id="p-notes"
                rows={2}
                value={form.notes}
                onChange={(e) => set('notes')(e.target.value)}
              />
            </div>
            {error && <p className="text-xs text-red">{error}</p>}
          </SheetBody>
          <SheetFooter>
            <Button type="button" variant="secondary" onClick={onClose}>
              Annuler
            </Button>
            <Button type="submit" disabled={create.isPending || update.isPending}>
              Enregistrer
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}
