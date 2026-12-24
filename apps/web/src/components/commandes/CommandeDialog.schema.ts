import { z } from 'zod';

export const commandeSchema = z.object({
  patient_id: z.string().min(1, 'Veuillez sélectionner un patient.'),
  prestataire_id: z.string().min(1, 'Veuillez sélectionner un laboratoire.'),
  nature_travail: z.string().min(1, 'La nature du travail est obligatoire.'),
  type_workflow: z.enum(['simple', 'complexe']),
  date_empreinte: z.string().min(1, "La date d'empreinte est obligatoire."),
  delai_jours: z
    .number({ invalid_type_error: 'Délai invalide.' })
    .int()
    .min(1, 'Minimum 1 jour.')
    .max(90, 'Maximum 90 jours.'),
  date_livraison_estimee: z.string(),
  dents: z.array(z.string()),
  materiau: z.string(),
  teinte: z.string(),
  prix_prestataire: z.string().refine(
    (val) => val === '' || (!isNaN(Number(val)) && Number(val) >= 0),
    { message: 'Le prix doit être un nombre positif ou nul.' },
  ),
  marque_implant: z.string(),
  lien_3shape: z.string().refine(
    (val) =>
      !val.trim() ||
      val.trim().startsWith('http://') ||
      val.trim().startsWith('https://'),
    { message: "L'URL doit commencer par http:// ou https://" },
  ),
  notes: z.string(),
});

export type CommandeFormValues = z.infer<typeof commandeSchema>;
