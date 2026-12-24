import { useState, useEffect, useMemo } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import {
  useCreateCommandeEmpreinte,
  useUpdateCommandeEmpreinte,
} from '@/hooks/commandesEmpreintes';
import { useSearchPatients, usePatient } from '@/hooks/patients';
import { useSearchPrestataires, usePrestataire } from '@/hooks/prestataires';
import type { CommandeEmpreinte } from '@/api/types';
import { ToothSelector } from '@/components/common/ToothSelector';
import { Combobox } from '@/components/common/Combobox';
import { DatePicker } from '@/components/common/DatePicker';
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Loader2, PackagePlus, ExternalLink } from 'lucide-react';
import { toast } from 'sonner';
import { humanizeError } from '@/lib/errors';
import { commandeSchema, type CommandeFormValues } from './CommandeDialog.schema';

function useDebouncedValue(value: string, ms = 300) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return debounced;
}

export function CommandeDialog({
  open,
  onOpenChange,
  commandeToEdit,
  defaultPatientId,
  defaultPrestation,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  commandeToEdit?: CommandeEmpreinte | null;
  defaultPatientId?: number;
  defaultPrestation?: {
    id: number;
    libelle: string;
    dents?: string | null;
  } | null;
}) {
  const createCmd = useCreateCommandeEmpreinte();
  const updateCmd = useUpdateCommandeEmpreinte();
  const todayStr = new Date().toISOString().split('T')[0];

  const {
    register,
    handleSubmit,
    control,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm<CommandeFormValues>({
    resolver: zodResolver(commandeSchema),
    defaultValues: {
      patient_id: defaultPatientId ? String(defaultPatientId) : '',
      prestataire_id: '',
      nature_travail: '',
      type_workflow: 'simple',
      date_empreinte: todayStr,
      delai_jours: 7,
      date_livraison_estimee: '',
      dents: [],
      materiau: '',
      teinte: '',
      prix_prestataire: '',
      marque_implant: '',
      lien_3shape: '',
      notes: '',
    },
  });

  const [patientSearch, setPatientSearch] = useState('');
  const debouncedPatientSearch = useDebouncedValue(patientSearch);
  const patientsQ = useSearchPatients(debouncedPatientSearch);
  const selectedPatientId = watch('patient_id');
  const selectedPatientQ = usePatient(selectedPatientId ? Number(selectedPatientId) : null);

  const patientOptions = useMemo(() => {
    const items = patientsQ.data?.items ?? [];
    const opts = items.map((p: { id: number; nom: string; prenom: string }) => ({
      value: String(p.id),
      label: `${p.nom.toUpperCase()} ${p.prenom}`,
    }));
    if (selectedPatientQ.data?.patient) {
      const p = selectedPatientQ.data.patient;
      const id = String(p.id);
      if (!opts.some((o) => o.value === id)) {
        opts.unshift({ value: id, label: `${p.nom.toUpperCase()} ${p.prenom}` });
      }
    }
    return opts;
  }, [patientsQ.data, selectedPatientQ.data]);

  const [prestataireSearch, setPrestataireSearch] = useState('');
  const debouncedPrestataireSearch = useDebouncedValue(prestataireSearch);
  const prestatairesQ = useSearchPrestataires(debouncedPrestataireSearch, 'prothesiste');
  const selectedPrestataireId = watch('prestataire_id');
  const selectedPrestataireQ = usePrestataire(
    selectedPrestataireId ? Number(selectedPrestataireId) : null
  );

  const prestataireOptions = useMemo(() => {
    const items = prestatairesQ.data?.items ?? [];
    const mapOption = (pr: {
      id: number;
      nom: string;
      company_name?: string | null;
      contact_firstname?: string | null;
      contact_lastname?: string | null;
      prenom?: string | null;
    }) => {
      const contact =
        [pr.contact_firstname, pr.contact_lastname].filter(Boolean).join(' ') || pr.prenom;
      return {
        value: String(pr.id),
        label: pr.company_name || pr.nom,
        sublabel: contact ? `Contact : ${contact}` : undefined,
      };
    };
    const opts = items.map(mapOption);
    if (selectedPrestataireQ.data?.prestataire) {
      const pr = selectedPrestataireQ.data.prestataire;
      const id = String(pr.id);
      if (!opts.some((o) => o.value === id)) {
        opts.unshift(mapOption(pr));
      }
    }
    return opts;
  }, [prestatairesQ.data, selectedPrestataireQ.data]);

  const [isEstimeeManual, setIsEstimeeManual] = useState(false);
  const dateEmpreinte = watch('date_empreinte');
  const delaiJours = watch('delai_jours');

  useEffect(() => {
    if (!isEstimeeManual && dateEmpreinte) {
      try {
        const d = new Date(dateEmpreinte);
        d.setDate(d.getDate() + (Number(delaiJours) || 0));
        setValue('date_livraison_estimee', d.toISOString().split('T')[0]);
      } catch {
        /* noop */
      }
    }
  }, [dateEmpreinte, delaiJours, isEstimeeManual, setValue]);

  useEffect(() => {
    if (!open) return;
    if (commandeToEdit) {
      reset({
        patient_id: String(commandeToEdit.patient_id),
        prestataire_id: String(commandeToEdit.prestataire_id),
        nature_travail: commandeToEdit.nature_travail || '',
        type_workflow: (commandeToEdit.type_workflow as 'simple' | 'complexe') || 'simple',
        date_empreinte: commandeToEdit.date_empreinte || todayStr,
        delai_jours: commandeToEdit.delai_jours || 7,
        date_livraison_estimee: commandeToEdit.date_livraison_estimee || '',
        dents: commandeToEdit.dents
          ? commandeToEdit.dents
              .split(',')
              .map((s) => s.trim())
              .filter(Boolean)
          : [],
        materiau: commandeToEdit.materiau || '',
        teinte: commandeToEdit.teinte || '',
        prix_prestataire: commandeToEdit.prix_prestataire
          ? String(commandeToEdit.prix_prestataire)
          : '',
        marque_implant: commandeToEdit.marque_implant || '',
        lien_3shape: commandeToEdit.lien_3shape || '',
        notes: commandeToEdit.notes || '',
      });
      setIsEstimeeManual(true);
    } else if (defaultPrestation) {
      reset({
        patient_id: defaultPatientId ? String(defaultPatientId) : '',
        prestataire_id: '',
        nature_travail: defaultPrestation.libelle || '',
        type_workflow: 'simple',
        date_empreinte: todayStr,
        delai_jours: 7,
        date_livraison_estimee: '',
        dents: defaultPrestation.dents
          ? defaultPrestation.dents
              .split(',')
              .map((s) => s.trim())
              .filter(Boolean)
          : [],
        materiau: '',
        teinte: '',
        prix_prestataire: '',
        marque_implant: '',
        lien_3shape: '',
        notes: '',
      });
      setIsEstimeeManual(false);
    } else {
      reset({
        patient_id: defaultPatientId ? String(defaultPatientId) : '',
        prestataire_id: '',
        nature_travail: '',
        type_workflow: 'simple',
        date_empreinte: todayStr,
        delai_jours: 7,
        date_livraison_estimee: '',
        dents: [],
        materiau: '',
        teinte: '',
        prix_prestataire: '',
        marque_implant: '',
        lien_3shape: '',
        notes: '',
      });
      setIsEstimeeManual(false);
    }
    setPatientSearch('');
    setPrestataireSearch('');
  }, [open, commandeToEdit, defaultPatientId, defaultPrestation, reset, todayStr]);

  function onSubmit(values: CommandeFormValues) {
    const payload = {
      patient_id: Number(values.patient_id),
      prestataire_id: Number(values.prestataire_id),
      nature_travail: values.nature_travail.trim(),
      date_empreinte: values.date_empreinte,
      delai_jours: values.delai_jours,
      type_workflow: values.type_workflow,
      date_livraison_estimee: values.date_livraison_estimee || undefined,
      marque_implant: values.marque_implant.trim() || undefined,
      materiau: values.materiau.trim() || undefined,
      teinte: values.teinte.trim() || undefined,
      dents: values.dents.join(', '),
      prix_prestataire: Number(values.prix_prestataire) || 0,
      lien_3shape: values.lien_3shape.trim() || undefined,
      notes: values.notes.trim() || undefined,
      prestation_ids: commandeToEdit?.prestation_ids ?? (defaultPrestation ? [defaultPrestation.id] : undefined),
    };

    if (commandeToEdit?.id) {
      updateCmd.mutate(
        { id: commandeToEdit.id, body: payload },
        {
          onSuccess: () => {
            toast.success('Commande mise à jour avec succès.');
            onOpenChange(false);
          },
          onError: (err) => toast.error(humanizeError(err)),
        }
      );
    } else {
      createCmd.mutate(payload, {
        onSuccess: () => {
          toast.success('Commande créée avec succès.');
          onOpenChange(false);
        },
        onError: (err) => toast.error(humanizeError(err)),
      });
    }
  }

  const isPending = createCmd.isPending || updateCmd.isPending;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="sm:max-w-2xl flex flex-col p-0">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <PackagePlus className="size-5 text-navy" />
            {commandeToEdit
              ? "Édition de la Commande d'Empreinte"
              : "Nouvelle Commande d'Empreinte / Prothèse"}
          </SheetTitle>
          <SheetDescription>
            Renseignez les détails du travail prothétique confié au laboratoire partenaire.
          </SheetDescription>
        </SheetHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col flex-1 min-h-0">
          <SheetBody className="space-y-4 py-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="cmd-patient">Patient *</Label>
                <Controller
                  name="patient_id"
                  control={control}
                  render={({ field }) => (
                    <Combobox
                      id="cmd-patient"
                      options={patientOptions}
                      value={field.value}
                      onChange={field.onChange}
                      onSearchChange={setPatientSearch}
                      loading={patientsQ.isLoading}
                      placeholder="Rechercher un patient…"
                      searchPlaceholder="Nom, prénom…"
                      emptyText="Aucun patient trouvé."
                      disabled={!!defaultPatientId}
                    />
                  )}
                />
                {errors.patient_id && (
                  <p className="text-xs text-red">{errors.patient_id.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-prestataire">Laboratoire Prestataire *</Label>
                <Controller
                  name="prestataire_id"
                  control={control}
                  render={({ field }) => (
                    <Combobox
                      id="cmd-prestataire"
                      options={prestataireOptions}
                      value={field.value}
                      onChange={field.onChange}
                      onSearchChange={setPrestataireSearch}
                      loading={prestatairesQ.isLoading}
                      placeholder="Rechercher un laboratoire…"
                      searchPlaceholder="Nom du labo…"
                      emptyText="Aucun laboratoire trouvé."
                    />
                  )}
                />
                {errors.prestataire_id && (
                  <p className="text-xs text-red">{errors.prestataire_id.message}</p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="cmd-nature">Nature du travail *</Label>
                <Input
                  id="cmd-nature"
                  placeholder="Ex: Couronne Zircone 16, Bridge 3 él. 24-26…"
                  {...register('nature_travail')}
                />
                {errors.nature_travail && (
                  <p className="text-xs text-red">{errors.nature_travail.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-workflow">Type de Workflow</Label>
                <Controller
                  name="type_workflow"
                  control={control}
                  render={({ field }) => (
                    <Select value={field.value} onValueChange={field.onChange}>
                      <SelectTrigger id="cmd-workflow">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="simple">Simple (Direct Livraison / Pose)</SelectItem>
                        <SelectItem value="complexe">
                          Complexe (Étapes Essayage Armature / Biscuit)
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  )}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="space-y-1.5">
                <Label htmlFor="cmd-date-emp">Date d'empreinte *</Label>
                <Controller
                  name="date_empreinte"
                  control={control}
                  render={({ field }) => (
                    <DatePicker
                      id="cmd-date-emp"
                      value={field.value || ''}
                      onChange={field.onChange}
                    />
                  )}
                />
                {errors.date_empreinte && (
                  <p className="text-xs text-red">{errors.date_empreinte.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-delai">Délai (jours)</Label>
                <Input
                  id="cmd-delai"
                  type="number"
                  min={1}
                  max={90}
                  {...register('delai_jours', {
                    valueAsNumber: true,
                    onChange: () => setIsEstimeeManual(false),
                  })}
                />
                {errors.delai_jours && (
                  <p className="text-xs text-red">{errors.delai_jours.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-date-est">Livraison estimée</Label>
                <Controller
                  name="date_livraison_estimee"
                  control={control}
                  render={({ field }) => (
                    <DatePicker
                      id="cmd-date-est"
                      value={field.value || ''}
                      onChange={(iso) => {
                        setIsEstimeeManual(true);
                        field.onChange(iso);
                      }}
                    />
                  )}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Dents concernées (Sélection FDI)</Label>
              <Controller
                name="dents"
                control={control}
                render={({ field }) => (
                  <ToothSelector value={field.value} onChange={field.onChange} />
                )}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="space-y-1.5">
                <Label htmlFor="cmd-materiau">Matériau</Label>
                <Input
                  id="cmd-materiau"
                  placeholder="Ex: Zircone, Céramo-métal…"
                  {...register('materiau')}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-teinte">Teinte</Label>
                <Input id="cmd-teinte" placeholder="Ex: A2, A3, BL2…" {...register('teinte')} />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-prix">Prix Prestataire</Label>
                <Input
                  id="cmd-prix"
                  type="number"
                  step="0.01"
                  min={0}
                  placeholder="0.00"
                  {...register('prix_prestataire')}
                />
                {errors.prix_prestataire && (
                  <p className="text-xs text-red">{errors.prix_prestataire.message}</p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="cmd-implant">Marque implant (optionnel)</Label>
                <Input
                  id="cmd-implant"
                  placeholder="Ex: Straumann, Nobel, Zimmer…"
                  {...register('marque_implant')}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="cmd-3shape" className="flex items-center gap-1.5">
                  <ExternalLink className="size-3.5 text-blue-600" />
                  Lien 3Shape Communicate
                </Label>
                <Input
                  id="cmd-3shape"
                  placeholder="https://portal.3shapecommunicate.com/case/view/…"
                  {...register('lien_3shape')}
                />
                {errors.lien_3shape && (
                  <p className="text-xs text-red">{errors.lien_3shape.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="cmd-notes">Notes / Instructions laboratoire</Label>
              <Textarea
                id="cmd-notes"
                rows={2}
                placeholder="Remarques particulières, instructions d'essayage…"
                {...register('notes')}
              />
            </div>
          </SheetBody>

          <SheetFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Annuler
            </Button>
            <Button
              type="submit"
              disabled={isPending}
              className="bg-navy hover:bg-navy/90 text-white"
            >
              {isPending && <Loader2 className="size-4 animate-spin mr-1" />}
              {commandeToEdit ? 'Enregistrer les modifications' : 'Créer la commande'}
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}
