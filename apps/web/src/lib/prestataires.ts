import type { ComboboxOption } from '@/components/common/Combobox';
import { humanize } from './format';

export const PRESTATAIRE_TYPE_OPTIONS: ComboboxOption[] = [
  { value: 'prothesiste', label: 'Prothésiste / Laboratoire de prothèse', keywords: 'labo prothese couronne bridge dentaire' },
  { value: 'labo_aligneurs', label: 'Laboratoire d\'aligneurs & orthodontie', keywords: 'gouttiere aligneur ortho' },
  { value: 'labo_implantologie', label: 'Laboratoire d\'implantologie & CFAO 3D', keywords: 'guide chirurgical implant cfao 3d' },
  { value: 'labo_analyse', label: 'Laboratoire d\'analyses médicales', keywords: 'prise de sang biologie' },

  { value: 'fournisseur_implants', label: 'Fournisseur d\'implants & accastillage', keywords: 'implant pilier osstem straumann' },
  { value: 'fournisseur_consommables', label: 'Fournisseur de consommables & produits', keywords: 'gants masques resine ciment promosciences' },
  { value: 'fournisseur_materiel', label: 'Fournisseur d\'équipements & fauteuils', keywords: 'fauteuil unit moteur turbine' },
  { value: 'fournisseur_radiologie', label: 'Fournisseur d\'imagerie & radiologie', keywords: 'rvg cone beam radio sensor 3d' },

  { value: 'maintenance_materiel', label: 'Maintenance matériel dentaire & SAV', keywords: 'reparation sav depannage' },
  { value: 'maintenance_informatique', label: 'Maintenance informatique & réseaux', keywords: 'pc reseau serveur maintenance' },
  { value: 'logiciel_sante', label: 'Éditeur de logiciel médical / CRM', keywords: 'logiciel licence' },
  { value: 'dasri', label: 'Traitement déchets infectieux (DASRI)', keywords: 'dechets aiguilles dasri' },

  { value: 'medecin_specialiste', label: 'Médecin / Spécialiste consultant', keywords: 'docteur endodontiste parodontiste' },
  { value: 'assistant_remplacant', label: 'Personnel soignant / Assistant(e)', keywords: 'assistante remplacement' },
  { value: 'prestataire_nettoyage', label: 'Nettoyage & Hygiène des locaux', keywords: 'agent entretien hygiene' },

  { value: 'banque_assurance', label: 'Banque & Organisme financier', keywords: 'bts banque credit prêt' },
  { value: 'expert_comptable', label: 'Expert-comptable & Conseil', keywords: 'comptabilite bilan juriste' },
  { value: 'assurance_mutuelle', label: 'Assurance & Mutuelle', keywords: 'rc pro assurance' },

  { value: 'autre', label: 'Autre prestataire', keywords: 'divers' },
];

export function getPrestataireTypeLabel(type: string | null | undefined): string {
  if (!type) return 'Non spécifié';
  const found = PRESTATAIRE_TYPE_OPTIONS.find((opt) => opt.value === type);
  if (found) return found.label;
  return humanize(type);
}

export function isProthesisteType(type: string | null | undefined): boolean {
  if (!type) return false;
  return (
    type === 'prothesiste' ||
    type.startsWith('labo_')
  );
}
