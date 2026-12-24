import type { CommandeEmpreinte } from '@/api/types';
import { Badge } from '@/components/ui/badge';
import {
  CheckCircle2,
  Clock,
  Send,
  Sparkles,
  RefreshCw,
  PackageCheck,
  CalendarDays,
} from 'lucide-react';

interface CommandeTimelineProps {
  commande: CommandeEmpreinte;
  compact?: boolean;
}

export function CommandeTimeline({ commande, compact = false }: CommandeTimelineProps) {
  const isComplexe = commande.type_workflow === 'complexe';

  // Determine stage flags based on statut
  const isArmatureDone =
    commande.statut === 'biscuit_delivered' ||
    commande.statut === 'biscuit_fitted' ||
    commande.statut === 'delivered' ||
    commande.statut === 'fitted' ||
    commande.statut === 'essayage_biscuit' ||
    commande.statut === 'livree' ||
    commande.statut === 'posee';
  const isArmatureCurrent =
    commande.statut === 'armature_delivered' ||
    commande.statut === 'armature_fitted' ||
    commande.statut === 'essayage_armature';

  const isBiscuitDone =
    commande.statut === 'delivered' ||
    commande.statut === 'fitted' ||
    commande.statut === 'livree' ||
    commande.statut === 'posee';
  const isBiscuitCurrent =
    commande.statut === 'biscuit_delivered' ||
    commande.statut === 'biscuit_fitted' ||
    commande.statut === 'essayage_biscuit';

  const isLivree =
    commande.statut === 'delivered' ||
    commande.statut === 'fitted' ||
    commande.statut === 'livree' ||
    commande.statut === 'posee';
  const isPosee = commande.statut === 'fitted' || commande.statut === 'posee';
  const isRetouche =
    commande.statut === 'in_retouch' ||
    commande.statut === 'en_retouche' ||
    !!commande.motif_retouche;

  if (compact) {
    return (
      <div className="space-y-1.5 text-xs">
        {/* Dates principales */}
        <div className="flex items-center gap-1.5 text-ink">
          <Send className="size-3 text-blue-600 shrink-0" />
          <span>Emp: <strong className="font-medium">{commande.date_empreinte}</strong></span>
        </div>

        {isComplexe && (
          <div className="flex items-center gap-1 flex-wrap">
            <Badge
              variant="outline"
              className={`text-[10px] py-0 px-1.5 ${
                isArmatureDone
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : isArmatureCurrent
                  ? 'bg-blue-50 text-blue-700 border-blue-200 animate-pulse'
                  : 'bg-gray-50 text-muted border-gray-200'
              }`}
            >
              {isArmatureDone ? '✓ Armature' : 'Armature'}
            </Badge>
            <Badge
              variant="outline"
              className={`text-[10px] py-0 px-1.5 ${
                isBiscuitDone
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : isBiscuitCurrent
                  ? 'bg-indigo-50 text-indigo-700 border-indigo-200 animate-pulse'
                  : 'bg-gray-50 text-muted border-gray-200'
              }`}
            >
              {isBiscuitDone ? '✓ Biscuit' : 'Biscuit'}
            </Badge>
          </div>
        )}

        {isRetouche && (
          <div className="flex items-center gap-1 text-rose-700 bg-rose-50 border border-rose-200 px-1.5 py-0.5 rounded text-[11px]">
            <RefreshCw className="size-3 shrink-0" />
            <span className="truncate max-w-[180px]">
              Retouche ({commande.date_renvoi_labo || 'Labo'}): {commande.motif_retouche || 'En cours'}
            </span>
          </div>
        )}

        <div className="flex items-center gap-1.5 text-muted">
          <Clock className="size-3 text-amber-600 shrink-0" />
          <span>Est: <span className="font-medium text-amber-800">{commande.date_livraison_estimee}</span></span>
        </div>

        {commande.date_livraison_reelle && (
          <div className="flex items-center gap-1.5 text-emerald-700">
            <PackageCheck className="size-3 text-emerald-600 shrink-0" />
            <span>Livré: <strong className="font-medium">{commande.date_livraison_reelle}</strong></span>
          </div>
        )}

        {commande.date_pose && (
          <div className="flex items-center gap-1.5 text-purple-700">
            <Sparkles className="size-3 text-purple-600 shrink-0" />
            <span>Posé: <strong className="font-medium">{commande.date_pose}</strong></span>
          </div>
        )}
      </div>
    );
  }

  // Stepper d'avancement complet
  return (
    <div className="p-3 bg-bg/40 rounded-lg border border-line space-y-3">
      <div className="text-xs font-semibold text-ink flex items-center gap-1.5">
        <CalendarDays className="size-3.5 text-navy" />
        Historique & Avancement du travail ({commande.type_workflow === 'complexe' ? 'Workflow Complexe' : 'Workflow Simple'})
      </div>

      <ol className="relative border-l border-line ml-2.5 space-y-2.5 text-xs">
        {/* Step 1: Empreinte */}
        <li className="ml-4">
          <div className="absolute -left-1.5 mt-1.5 size-3 rounded-full bg-blue-600 ring-4 ring-white" />
          <div className="font-medium text-ink flex items-center justify-between">
            <span>Prise d'empreinte & Envoi</span>
            <span className="text-muted text-[11px]">{commande.date_empreinte}</span>
          </div>
          <div className="text-muted text-[11px]">Commande transmise au laboratoire</div>
        </li>

        {/* Step 2: Armature (si complexe) */}
        {isComplexe && (
          <li className="ml-4">
            <div
              className={`absolute -left-1.5 mt-1.5 size-3 rounded-full ring-4 ring-white ${
                isArmatureDone ? 'bg-emerald-600' : isArmatureCurrent ? 'bg-blue-600' : 'bg-gray-300'
              }`}
            />
            <div className="font-medium text-ink flex items-center justify-between">
              <span className={isArmatureCurrent ? 'text-blue-700 font-semibold' : ''}>
                Étape Armature
              </span>
              {isArmatureDone && <CheckCircle2 className="size-3.5 text-emerald-600 inline" />}
            </div>
            <div className="text-muted text-[11px]">
              {commande.statut === 'armature_delivered'
                ? 'Armature reçue au cabinet · En attente essayage'
                : commande.statut === 'armature_fitted' || commande.statut === 'essayage_armature'
                ? 'Armature essayée en bouche'
                : isArmatureDone
                ? 'Armature validée'
                : 'Structure brute à fabriquer & livrer'}
            </div>
          </li>
        )}

        {/* Step 3: Biscuit (si complexe) */}
        {isComplexe && (
          <li className="ml-4">
            <div
              className={`absolute -left-1.5 mt-1.5 size-3 rounded-full ring-4 ring-white ${
                isBiscuitDone ? 'bg-emerald-600' : isBiscuitCurrent ? 'bg-indigo-600' : 'bg-gray-300'
              }`}
            />
            <div className="font-medium text-ink flex items-center justify-between">
              <span className={isBiscuitCurrent ? 'text-indigo-700 font-semibold' : ''}>
                Étape Biscuit (Céramique)
              </span>
              {isBiscuitDone && <CheckCircle2 className="size-3.5 text-emerald-600 inline" />}
            </div>
            <div className="text-muted text-[11px]">
              {commande.statut === 'biscuit_delivered'
                ? 'Biscuit livré au cabinet · En attente essayage'
                : commande.statut === 'biscuit_fitted' || commande.statut === 'essayage_biscuit'
                ? 'Biscuit essayé en bouche'
                : isBiscuitDone
                ? 'Biscuit validé'
                : 'Céramique à fabriquer & livrer'}
            </div>
          </li>
        )}

        {/* Step Retouche si applicable */}
        {isRetouche && (
          <li className="ml-4 bg-rose-50/80 p-2 rounded border border-rose-200">
            <div className="absolute -left-1.5 mt-1.5 size-3 rounded-full bg-rose-600 ring-4 ring-white" />
            <div className="font-semibold text-rose-800 flex items-center justify-between">
              <span className="flex items-center gap-1">
                <RefreshCw className="size-3 text-rose-600" />
                Retouche / Réfection Labo
              </span>
              {commande.date_renvoi_labo && (
                <span className="text-rose-600 text-[11px]">{commande.date_renvoi_labo}</span>
              )}
            </div>
            {commande.motif_retouche && (
              <div className="text-rose-700 text-[11px] mt-0.5">
                Motif: {commande.motif_retouche}
              </div>
            )}
          </li>
        )}

        {/* Step Livraison */}
        <li className="ml-4">
          <div
            className={`absolute -left-1.5 mt-1.5 size-3 rounded-full ring-4 ring-white ${
              isLivree ? 'bg-emerald-600' : 'bg-amber-500'
            }`}
          />
          <div className="font-medium text-ink flex items-center justify-between">
            <span>Livraison Cabinet</span>
            <span className="text-[11px]">
              {commande.date_livraison_reelle ? (
                <strong className="text-emerald-700">{commande.date_livraison_reelle}</strong>
              ) : (
                <span className="text-amber-700">Est. {commande.date_livraison_estimee}</span>
              )}
            </span>
          </div>
        </li>

        {/* Step Pose */}
        <li className="ml-4">
          <div
            className={`absolute -left-1.5 mt-1.5 size-3 rounded-full ring-4 ring-white ${
              isPosee ? 'bg-purple-600' : 'bg-gray-300'
            }`}
          />
          <div className="font-medium text-ink flex items-center justify-between">
            <span className={isPosee ? 'text-purple-800 font-semibold' : ''}>
              Pose en bouche & validation
            </span>
            {commande.date_pose && (
              <strong className="text-purple-700 text-[11px]">{commande.date_pose}</strong>
            )}
          </div>
        </li>
      </ol>
    </div>
  );
}
