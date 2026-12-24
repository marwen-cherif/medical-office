import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Loader2, Save, ToggleLeft } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { humanizeError } from '@/lib/errors';
import { useFeatureSettings, useSetFeatureSettings } from '@/hooks/queries';
import { DocumentsDirCard } from './DocumentsDirCard';

export function FonctionnalitesTab() {
  const settings = useFeatureSettings();
  const saveSettings = useSetFeatureSettings();

  const [whatsappApiEnabled, setWhatsappApiEnabled] = useState(false);
  const [emailingEnabled, setEmailingEnabled] = useState(true);
  const [commandesEmpreintesEnabled, setCommandesEmpreintesEnabled] = useState(false);

  useEffect(() => {
    if (!settings.data) return;
    const wa = settings.data.whatsapp_api_enabled || false;
    const em = settings.data.emailing_enabled ?? true;
    const ce = settings.data.commandes_empreintes_enabled || false;
    Promise.resolve().then(() => {
      setWhatsappApiEnabled(wa);
      setEmailingEnabled(em);
      setCommandesEmpreintesEnabled(ce);
    });
  }, [settings.data]);

  function onSave() {
    saveSettings.mutate(
      {
        whatsapp_api_enabled: whatsappApiEnabled,
        emailing_enabled: emailingEnabled,
        commandes_empreintes_enabled: commandesEmpreintesEnabled,
      },
      {
        onSuccess: () => toast.success('Fonctionnalités mises à jour.'),
        onError: (e) => toast.error(humanizeError(e)),
      }
    );
  }

  const isLoading = settings.isLoading;

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ToggleLeft className="size-4" /> Activation des Fonctionnalités
          </CardTitle>
          <CardDescription>
            Activez ou désactivez les modules optionnels du cabinet.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {isLoading && <p className="text-sm text-muted">Chargement…</p>}
          {settings.isError && <p className="text-sm text-red">{humanizeError(settings.error)}</p>}

          <div className="space-y-4">
            <div className="flex items-start space-x-3 p-4 rounded-lg border bg-muted/20">
              <Checkbox
                id="feature-whatsapp-api"
                checked={whatsappApiEnabled}
                onCheckedChange={(c) => setWhatsappApiEnabled(!!c)}
              />
              <div className="grid gap-1.5 leading-none">
                <Label htmlFor="feature-whatsapp-api" className="font-semibold cursor-pointer">
                  API Meta WhatsApp Cloud
                </Label>
                <p className="text-sm text-muted-foreground leading-relaxed mt-1">
                  {
                    "Permet d'envoyer des documents (notes d'honoraires, devis...) automatiquement aux patients par WhatsApp en utilisant l'API officielle de Meta."
                  }
                </p>
              </div>
            </div>

            <div className="flex items-start space-x-3 p-4 rounded-lg border bg-muted/20">
              <Checkbox
                id="feature-emailing"
                checked={emailingEnabled}
                onCheckedChange={(c) => setEmailingEnabled(!!c)}
              />
              <div className="grid gap-1.5 leading-none">
                <Label htmlFor="feature-emailing" className="font-semibold cursor-pointer">
                  {"Emailing et Modèles d'email"}
                </Label>
                <p className="text-sm text-muted-foreground leading-relaxed mt-1">
                  {
                    "Permet d'envoyer des documents par email via Mailjet et de gérer des modèles d'email personnalisés."
                  }
                </p>
              </div>
            </div>

            <div className="flex items-start space-x-3 p-4 rounded-lg border bg-muted/20">
              <Checkbox
                id="feature-commandes-empreintes"
                checked={commandesEmpreintesEnabled}
                onCheckedChange={(c) => setCommandesEmpreintesEnabled(!!c)}
              />
              <div className="grid gap-1.5 leading-none">
                <Label
                  htmlFor="feature-commandes-empreintes"
                  className="font-semibold cursor-pointer whitespace-normal leading-snug"
                >
                  Carnet de Commandes d'Empreintes & Prothèses
                </Label>
                <p className="text-sm text-muted-foreground leading-relaxed mt-1">
                  {
                    "Permet d'enregistrer et de suivre les empreintes dentaires, les essayages, les retouches prothétiques et les performances des laboratoires prestataires."
                  }
                </p>
              </div>
            </div>
          </div>

          <Button onClick={onSave} disabled={saveSettings.isPending || isLoading}>
            {saveSettings.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <Save className="size-4" />
            )}
            Enregistrer
          </Button>
        </CardContent>
      </Card>
      <DocumentsDirCard />
    </div>
  );
}
