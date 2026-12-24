/**
 * Automate d'états (State Machine) pour le suivi des commandes prothétiques.
 * 
 * Centralise les règles métier de transition pour les workflows 'simple' et 'complexe'.
 */

export type ProstheticOrderStatus =
  | 'ordered'
  | 'armature_delivered'
  | 'armature_fitted'
  | 'biscuit_delivered'
  | 'biscuit_fitted'
  | 'in_retouch'
  | 'delivered'
  | 'fitted'
  | 'cancelled'
  // Retrocompatibilité
  | 'commandee'
  | 'essayage_armature'
  | 'essayage_biscuit'
  | 'en_retouche'
  | 'livree'
  | 'posee'
  | 'annulee';

export interface StatusTransitionOption {
  status: ProstheticOrderStatus;
  label: string;
  actionText: string;
  iconName: 'PackageCheck' | 'CheckCircle2' | 'RefreshCw' | 'XCircle';
  tone: 'primary' | 'success' | 'warning' | 'purple' | 'danger';
}

const CANONICAL_STATUS_MAP: Record<string, ProstheticOrderStatus> = {
  commandee: 'ordered',
  essayage_armature: 'armature_fitted',
  essayage_biscuit: 'biscuit_fitted',
  en_retouche: 'in_retouch',
  livree: 'delivered',
  posee: 'fitted',
  annulee: 'cancelled',
};

export function normalizeProstheticStatus(status: string): ProstheticOrderStatus {
  if (!status) return 'ordered';
  const clean = status.trim().toLowerCase();
  return CANONICAL_STATUS_MAP[clean] || (clean as ProstheticOrderStatus);
}

/**
 * Graphe des transitions d'états autorisées selon le type de workflow.
 */
const TRANSITION_RULES: Record<string, ProstheticOrderStatus[]> = {
  // Workflow Simple
  'ordered:simple': ['delivered', 'cancelled'],
  'delivered:simple': ['fitted', 'in_retouch', 'cancelled'],
  'in_retouch:simple': ['delivered', 'cancelled'],

  // Workflow Complexe
  'ordered:complexe': ['armature_delivered', 'delivered', 'cancelled'],
  'armature_delivered:complexe': ['armature_fitted', 'in_retouch', 'cancelled'],
  'armature_fitted:complexe': ['biscuit_delivered', 'delivered', 'in_retouch', 'cancelled'],
  'biscuit_delivered:complexe': ['biscuit_fitted', 'in_retouch', 'cancelled'],
  'biscuit_fitted:complexe': ['delivered', 'in_retouch', 'cancelled'],
  'in_retouch:complexe': ['armature_delivered', 'biscuit_delivered', 'delivered', 'cancelled'],

  // Common terminal/delivered steps
  'delivered:complexe': ['fitted', 'in_retouch', 'cancelled'],
};

const TRANSITION_DETAILS: Record<string, Omit<StatusTransitionOption, 'status'>> = {
  armature_delivered: {
    label: 'Armature livrée',
    actionText: 'Marquer Armature livrée',
    iconName: 'PackageCheck',
    tone: 'primary',
  },
  armature_fitted: {
    label: 'Armature essayée',
    actionText: 'Marquer Armature essayée / posée',
    iconName: 'CheckCircle2',
    tone: 'primary',
  },
  biscuit_delivered: {
    label: 'Biscuit livré',
    actionText: 'Marquer Biscuit livré',
    iconName: 'PackageCheck',
    tone: 'purple',
  },
  biscuit_fitted: {
    label: 'Biscuit essayé',
    actionText: 'Marquer Biscuit essayé / posé',
    iconName: 'CheckCircle2',
    tone: 'purple',
  },
  delivered: {
    label: 'Prothèse livrée',
    actionText: 'Marquer Livraison finale (Prothèse livrée)',
    iconName: 'PackageCheck',
    tone: 'success',
  },
  fitted: {
    label: 'Prothèse posée',
    actionText: 'Marquer Posée en bouche',
    iconName: 'CheckCircle2',
    tone: 'success',
  },
  in_retouch: {
    label: 'En retouche',
    actionText: 'Signaler Retouche labo',
    iconName: 'RefreshCw',
    tone: 'warning',
  },
  cancelled: {
    label: 'Annulée',
    actionText: 'Annuler la commande',
    iconName: 'XCircle',
    tone: 'danger',
  },
};

/**
 * Retourne les options de transitions autorisées à partir de l'état actuel.
 */
export function getNextStatusTransitions(
  currentStatus: string,
  workflowType: string = 'simple'
): StatusTransitionOption[] {
  const normStatus = normalizeProstheticStatus(currentStatus);
  const wf = workflowType || 'simple';

  if (normStatus === 'fitted' || normStatus === 'cancelled') {
    return [];
  }

  const key = `${normStatus}:${wf}`;
  const allowed = TRANSITION_RULES[key] || ['delivered', 'fitted', 'cancelled'];

  return allowed
    .map((st) => {
      const details = TRANSITION_DETAILS[st];
      if (!details) return null;
      return {
        status: st,
        ...details,
      };
    })
    .filter((opt): opt is StatusTransitionOption => opt !== null);
}

/**
 * Vérifie si la transition vers nextStatus est valide selon l'automate.
 */
export function isValidStatusTransition(
  currentStatus: string,
  nextStatus: string,
  workflowType: string = 'simple'
): boolean {
  const curr = normalizeProstheticStatus(currentStatus);
  const nxt = normalizeProstheticStatus(nextStatus);

  if (curr === nxt) return true;

  const allowedOptions = getNextStatusTransitions(curr, workflowType);
  return allowedOptions.some((opt) => opt.status === nxt);
}
