import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bell,
  CalendarPlus,
  FileCheck,
  FileText,
  PackagePlus,
  Pencil,
  Stethoscope,
  Wallet,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { FloatingActionsMenu } from '@/components/common/FloatingActionsMenu';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { MoneySummary } from '@/components/common/MoneySummary';
import { PatientFormDialog } from '@/components/dialogs/PatientFormDialog';
import { humanizeError } from '@/lib/errors';
import { isoToFr } from '@/lib/format';
import { useShortcut } from '@/lib/shortcuts';
import { usePatient } from '@/hooks/patients';
import { useClinical } from '@/hooks/clinical';
import { useFeatureSettings } from '@/hooks/queries';
import type { Patient, Plan, Prestation, Rappel } from '@/api/types';
import { PlansActesTab } from './patient-detail/PlansActesTab';
import { DocumentsTab } from './patient-detail/DocumentsTab';
import { ReglementsTab } from './patient-detail/ReglementsTab';
import { HistoriqueTab } from './patient-detail/HistoriqueTab';
import { RappelsTab } from './patient-detail/RappelsTab';
import { EmpreintesTab } from './patient-detail/EmpreintesTab';
import { RappelFormDialog } from './rappels/RappelFormDialog';
import { PrestationDialog } from './patient-detail/PrestationDialog';
import { PlanDialog } from './patient-detail/PlanDialog';
import { GenerateDialog } from './patient-detail/GenerateDialog';
import { ReglerDialog } from './patient-detail/ReglerDialog';
import { CommandeDialog } from '@/components/commandes/CommandeDialog';
import { ClickToCopy } from '@/components/ui/click-to-copy';
import { WhatsAppIcon } from '@/components/icons/WhatsAppIcon';

/** Denture par défaut selon l'âge (enfant si < 13 ans). */
export function dentureFor(dateNaissance: string | null | undefined): 'adulte' | 'enfant' {
  if (!dateNaissance) return 'adulte';
  const d = new Date(dateNaissance);
  if (isNaN(d.getTime())) return 'adulte';
  const age = (Date.now() - d.getTime()) / (365.25 * 24 * 3600 * 1000);
  return age < 13 ? 'enfant' : 'adulte';
}

function IdRow({
  label,
  value,
  multiline,
}: {
  label: string;
  value?: string | null;
  multiline?: boolean;
}) {
  return (
    <div
      className={`flex justify-between gap-3 py-1 text-sm ${multiline ? 'items-start' : 'items-center'}`}
    >
      <span className="text-muted">{label}</span>
      {value ? (
        <ClickToCopy
          text={value}
          multiline={multiline}
          className="text-right text-ink max-w-[180px] lg:max-w-none"
        />
      ) : (
        <span className="text-right text-ink">—</span>
      )}
    </div>
  );
}

export function PatientDetail() {
  const params = useParams();
  const navigate = useNavigate();
  const id = Number(params.id);
  const validId = Number.isFinite(id) ? id : null;
  const detail = usePatient(validId);
  const clinical = useClinical(validId);
  const { data: featureSettings } = useFeatureSettings();
  const commandesEmpreintesEnabled = featureSettings?.commandes_empreintes_enabled ?? false;

  // Modales d'actions centralisées
  const [editPatient, setEditPatient] = useState<Patient | 'new' | null>(null);
  const [rappelTarget, setRappelTarget] = useState<Rappel | 'new' | null>(null);
  const [presTarget, setPresTarget] = useState<Prestation | 'new' | null>(null);
  const [planTarget, setPlanTarget] = useState<Plan | 'new' | null>(null);
  const [genState, setGenState] = useState<{
    open: boolean;
    mode: 'note' | 'generic';
    initialSelection?: number[];
  }>({ open: false, mode: 'generic' });
  const [reglerOpen, setReglerOpen] = useState(false);
  const [commandeOpen, setCommandeOpen] = useState(false);

  const plans = clinical.data?.plans.map((g) => g.plan) ?? [];
  const resteDu = clinical.data?.total_a_regler ?? detail.data?.solde.reste ?? 0;

  // Hooks de raccourcis clavier globaux pour la fiche patient
  useShortcut([
    {
      keys: 'alt+e',
      description: 'Modifier le patient',
      group: 'Fiche patient',
      enabled: !!detail.data,
      handler: () => detail.data && setEditPatient(detail.data.patient),
    },
    {
      keys: 'alt+a',
      description: 'Saisir un acte',
      group: 'Fiche patient',
      enabled: !!detail.data,
      handler: () => setPresTarget('new'),
    },
    {
      keys: 'alt+p',
      description: 'Nouveau plan de traitement',
      group: 'Fiche patient',
      enabled: !!detail.data,
      handler: () => setPlanTarget('new'),
    },
    {
      keys: 'alt+n',
      description: "Générer une note d'honoraires",
      group: 'Fiche patient',
      enabled: !!detail.data,
      handler: () => setGenState({ open: true, mode: 'note' }),
    },
    {
      keys: 'alt+d',
      description: 'Générer un document',
      group: 'Fiche patient',
      enabled: !!detail.data,
      handler: () => setGenState({ open: true, mode: 'generic' }),
    },
    {
      keys: 'alt+r',
      description: 'Régler le reste dû',
      group: 'Fiche patient',
      enabled: !!detail.data && resteDu > 0,
      handler: () => setReglerOpen(true),
    },
  ]);

  if (detail.isLoading) return <div className="p-8 text-muted">Chargement…</div>;
  if (detail.isError) return <div className="p-8 text-red">{humanizeError(detail.error)}</div>;
  if (!detail.data) return <div className="p-8 text-muted">Patient introuvable.</div>;

  const { patient, solde } = detail.data;
  const denture = dentureFor(patient.date_naissance);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center gap-3">
        <Button variant="outline" size="icon" onClick={() => navigate('/patients')} title="Retour à la liste">
          <ArrowLeft className="size-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">{patient.display}</h1>
          <p className="text-xs text-muted">Fiche détaillée du patient #{patient.id}</p>
        </div>
      </div>

      <div className="flex flex-col gap-6 lg:flex-row">
        <aside className="space-y-4 lg:w-72 lg:shrink-0">
          <Card className="border-line bg-white shadow-xs">
            <CardContent className="p-4 space-y-2">
              <IdRow label="Email" value={patient.email} />
              {patient.telephones && patient.telephones.length > 0 ? (
                <div className="my-2 border-t border-b border-line py-2 text-sm space-y-1">
                  <div className="text-muted mb-1 text-xs font-semibold uppercase tracking-wider">Téléphones</div>
                  {patient.telephones.map((t, idx) => (
                    <div key={idx} className="flex items-center justify-between gap-2 text-xs py-0.5">
                      <span className="bg-bg text-ink px-1.5 py-0.5 rounded text-[10px] font-medium border border-line select-none">
                        {t.relation}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <ClickToCopy text={t.telephone} className="font-mono text-ink text-right" />
                        {t.is_whatsapp && (
                          <span
                            className="inline-flex items-center shrink-0"
                            title="Compatible WhatsApp"
                          >
                            <WhatsAppIcon className="size-3.5 text-emerald-600" />
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <IdRow label="Téléphone" value={patient.telephone} />
              )}
              <IdRow label="Naissance" value={isoToFr(patient.date_naissance)} />
              <IdRow label="Adresse" value={patient.adresse} multiline />
              {patient.notes && (
                <div className="mt-2 border-t border-line pt-2 text-sm">
                  <div className="text-muted mb-1 text-xs font-semibold uppercase tracking-wider">Notes</div>
                  <ClickToCopy text={patient.notes} multiline className="text-ink text-left w-full" />
                </div>
              )}
            </CardContent>
          </Card>

          <MoneySummary
            layout="column"
            items={[
              { label: 'Dû', value: solde.du },
              { label: 'Encaissé', value: solde.encaisse, tone: 'green' },
              { label: 'Reste', value: solde.reste, tone: 'amber' },
            ]}
          />
        </aside>

        <div className="min-w-0 flex-1">
          <Tabs defaultValue="plans" className="flex flex-col gap-3">
            <TabsList>
              <TabsTrigger value="plans">Plans &amp; actes</TabsTrigger>
              <TabsTrigger value="documents">Documents</TabsTrigger>
              <TabsTrigger value="reglements">Règlements</TabsTrigger>
              {commandesEmpreintesEnabled && (
                <TabsTrigger value="empreintes">Empreintes &amp; Couronnes</TabsTrigger>
              )}
              <TabsTrigger value="rappels">Rappels</TabsTrigger>
              <TabsTrigger value="historique">Historique</TabsTrigger>
            </TabsList>
            <TabsContent value="plans" className="mt-0">
              <PlansActesTab patientId={id} denture={denture} />
            </TabsContent>
            <TabsContent value="documents" className="mt-0">
              <DocumentsTab patient={patient} denture={denture} />
            </TabsContent>
            <TabsContent value="reglements" className="mt-0">
              <ReglementsTab patientId={id} />
            </TabsContent>
            {commandesEmpreintesEnabled && (
              <TabsContent value="empreintes" className="mt-0">
                <EmpreintesTab patientId={id} />
              </TabsContent>
            )}
            <TabsContent value="rappels" className="mt-0">
              <RappelsTab patientId={id} />
            </TabsContent>
            <TabsContent value="historique" className="mt-0">
              <HistoriqueTab patientId={id} />
            </TabsContent>
          </Tabs>
        </div>
      </div>

      {/* Dialogues centralisés */}
      <PatientFormDialog target={editPatient} onClose={() => setEditPatient(null)} />
      <RappelFormDialog
        target={rappelTarget}
        onClose={() => setRappelTarget(null)}
        defaultPatientId={id}
      />
      <PrestationDialog
        patientId={id}
        target={presTarget}
        plans={plans}
        defaultDenture={denture}
        onCreated={(ids) => {
          setPresTarget(null);
          if (ids.length > 0) {
            setGenState({ open: true, mode: 'note', initialSelection: ids });
          }
        }}
        onClose={() => setPresTarget(null)}
      />
      <PlanDialog
        patientId={id}
        target={planTarget}
        defaultDenture={denture}
        onCreated={(ids) => {
          setPlanTarget(null);
          if (ids.length > 0) {
            setGenState({ open: true, mode: 'note', initialSelection: ids });
          }
        }}
        onClose={() => setPlanTarget(null)}
      />
      <GenerateDialog
        patientId={id}
        open={genState.open}
        mode={genState.mode}
        initialSelection={genState.initialSelection}
        defaultDenture={denture}
        onClose={() => setGenState({ open: false, mode: 'generic' })}
      />
      <ReglerDialog
        patientId={id}
        open={reglerOpen}
        onClose={() => setReglerOpen(false)}
      />
      {commandesEmpreintesEnabled && (
        <CommandeDialog
          open={commandeOpen}
          onOpenChange={setCommandeOpen}
          defaultPatientId={id}
        />
      )}

      {/* Menu d'action unifié flottant (FAB) */}
      <FloatingActionsMenu
        label="Actions"
        tooltipLabel="Actions rapides patient"
        primaryActions={[
          {
            label: 'Saisir un acte',
            icon: Stethoscope,
            shortcut: 'alt+a',
            tone: 'teal',
            onClick: () => setPresTarget('new'),
          },
          {
            label: "Note d'honoraires",
            icon: FileText,
            shortcut: 'alt+n',
            tone: 'blue',
            onClick: () => setGenState({ open: true, mode: 'note' }),
          },
          {
            label: 'Modifier le patient',
            icon: Pencil,
            shortcut: 'alt+e',
            tone: 'default',
            onClick: () => setEditPatient(patient),
          },
        ]}
        groups={[
          {
            label: 'Clinique',
            items: [
              {
                label: 'Saisir un acte',
                icon: Stethoscope,
                shortcut: 'alt+a',
                tone: 'teal',
                onClick: () => setPresTarget('new'),
              },
              {
                label: 'Nouveau plan',
                icon: CalendarPlus,
                shortcut: 'alt+p',
                tone: 'teal',
                onClick: () => setPlanTarget('new'),
              },
            ],
          },
          {
            label: 'Facturation & Documents',
            items: [
              {
                label: "Note d'honoraires",
                icon: FileText,
                shortcut: 'alt+n',
                tone: 'blue',
                onClick: () => setGenState({ open: true, mode: 'note' }),
              },
              {
                label: 'Générer un document',
                icon: FileCheck,
                shortcut: 'alt+d',
                tone: 'blue',
                onClick: () => setGenState({ open: true, mode: 'generic' }),
              },
              {
                label: 'Régler le solde dû',
                icon: Wallet,
                shortcut: 'alt+r',
                tone: 'green',
                disabled: resteDu <= 0,
                onClick: () => setReglerOpen(true),
              },
            ],
          },
          {
            label: 'Gestion & Suivi',
            items: [
              {
                label: 'Modifier le patient',
                icon: Pencil,
                shortcut: 'alt+e',
                tone: 'default',
                onClick: () => setEditPatient(patient),
              },
              {
                label: 'Planifier un rappel',
                icon: Bell,
                tone: 'amber',
                onClick: () => setRappelTarget('new'),
              },
              ...(commandesEmpreintesEnabled
                ? [
                    {
                      label: 'Commande prothèse',
                      icon: PackagePlus,
                      tone: 'purple' as const,
                      onClick: () => setCommandeOpen(true),
                    },
                  ]
                : []),
            ],
          },
        ]}
      />
    </div>
  );
}

