import {
  FileText,
  Mail,
  MessageSquare,
  Printer,
  Stethoscope,
  ToggleLeft,
  Bell,
} from 'lucide-react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useFeatureSettings } from '@/hooks/queries';
import { ModelesTab } from './parametrage/ModelesTab';
import { EmailsTab } from './parametrage/EmailsTab';
import { ImprimanteTab } from './parametrage/ImprimanteTab';
import { ActesTab } from './parametrage/ActesTab';
import { WhatsAppTab } from './parametrage/WhatsAppTab';
import { FonctionnalitesTab } from './parametrage/FonctionnalitesTab';
import { RappelsTab } from './parametrage/RappelsTab';

export function Parametrage() {
  const features = useFeatureSettings();
  const isWhatsAppEnabled = !!features.data?.whatsapp_api_enabled;
  const isEmailingEnabled = features.data?.emailing_enabled ?? true;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">Paramétrage du Cabinet</h1>
          <p className="mt-1 text-sm text-muted">
            {
              "Configuration des fonctionnalités optionnelles, modèles de documents, emails, imprimantes et catalogue d'actes."
            }
          </p>
        </div>
      </div>

      <Tabs defaultValue="modeles" className="flex flex-col gap-4">
        <TabsList>
          <TabsTrigger value="modeles">
            <FileText className="size-4" /> Modèles
          </TabsTrigger>
          {isEmailingEnabled && (
            <TabsTrigger value="emails">
              <Mail className="size-4" /> {"Modèles d'email"}
            </TabsTrigger>
          )}
          <TabsTrigger value="imprimante">
            <Printer className="size-4" /> Imprimante
          </TabsTrigger>
          {isWhatsAppEnabled && (
            <TabsTrigger value="whatsapp">
              <MessageSquare className="size-4" /> WhatsApp
            </TabsTrigger>
          )}
          <TabsTrigger value="actes">
            <Stethoscope className="size-4" /> Actes
          </TabsTrigger>
          <TabsTrigger value="rappels">
            <Bell className="size-4" /> Rappels
          </TabsTrigger>
          <TabsTrigger value="features">
            <ToggleLeft className="size-4" /> Fonctionnalités
          </TabsTrigger>
        </TabsList>

        <TabsContent value="modeles" className="mt-0">
          <ModelesTab />
        </TabsContent>
        {isEmailingEnabled && (
          <TabsContent value="emails" className="mt-0">
            <EmailsTab />
          </TabsContent>
        )}
        <TabsContent value="imprimante" className="mt-0">
          <ImprimanteTab />
        </TabsContent>
        {isWhatsAppEnabled && (
          <TabsContent value="whatsapp" className="mt-0">
            <WhatsAppTab />
          </TabsContent>
        )}
        <TabsContent value="actes" className="mt-0">
          <ActesTab />
        </TabsContent>
        <TabsContent value="rappels" className="mt-0">
          <RappelsTab />
        </TabsContent>
        <TabsContent value="features" className="mt-0">
          <FonctionnalitesTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}
