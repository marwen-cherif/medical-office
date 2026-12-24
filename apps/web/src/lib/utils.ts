import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/** Fusionne des classes Tailwind (convention shadcn/ui). */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Moyenne pondérée ; `null` si le poids total est nul (rien à moyenner). */
export function weightedAverage(entries: [value: number, weight: number][]): number | null {
  const totalWeight = entries.reduce((acc, [, weight]) => acc + weight, 0);
  if (totalWeight === 0) return null;
  return entries.reduce((acc, [value, weight]) => acc + value * weight, 0) / totalWeight;
}
