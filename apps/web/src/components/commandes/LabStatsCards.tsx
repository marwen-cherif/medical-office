import { useLabStats } from '@/hooks/commandesEmpreintes';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { CheckCircle2, Clock, AlertTriangle, Euro, Award } from 'lucide-react';
import { formatEuro } from '@/lib/format';
import { weightedAverage } from '@/lib/utils';

function calculateScore(ponctualite: number, retouche: number): number {
  const base = (ponctualite / 100) * 5;
  const penalty = (retouche / 100) * 1.5;
  const score = Math.max(1, Math.min(5, base - penalty));
  return Math.round(score * 20); // convert to %
}

function getRatingBadge(scorePct: number) {
  if (scorePct >= 90) {
    return <Badge className="bg-emerald-100 text-emerald-800 border-emerald-300">⭐️ {scorePct}% - Excellent</Badge>;
  } else if (scorePct >= 75) {
    return <Badge className="bg-blue-100 text-blue-800 border-blue-300">⭐️ {scorePct}% - Conforme</Badge>;
  } else if (scorePct >= 60) {
    return <Badge className="bg-amber-100 text-amber-800 border-amber-300">⭐️ {scorePct}% - Satisfaisant</Badge>;
  } else {
    return <Badge className="bg-rose-100 text-rose-800 border-rose-300">⭐️ {scorePct}% - À Surveiller</Badge>;
  }
}


export function LabStatsCards() {
  const { data: statsData, isLoading } = useLabStats();

  const stats = statsData?.items || [];
  if (isLoading) {
    return <div className="p-8 text-center text-muted">Chargement des statistiques...</div>;
  }
  if (stats.length === 0) {
    return (
      <div className="p-8 text-center text-muted border border-line rounded-lg bg-white">
        Aucune donnée prestataire disponible pour le moment.
      </div>
    );
  }

  const totalCommandes = stats.reduce((acc, s) => acc + s.total_commandes, 0);
  // Pondéré par le volume : un labo sans commande (ou sans livraison) ne fausse pas la moyenne.
  const avgPonctualite = weightedAverage(stats.map((s) => [s.taux_ponctualite, s.total_livrees]));
  const avgDelai = weightedAverage(stats.map((s) => [s.delai_moyen_reel, s.total_livrees]));
  const avgRetouche = weightedAverage(stats.map((s) => [s.taux_retouche, s.total_commandes]));
  const totalEngage = stats.reduce((acc, s) => acc + s.total_engage, 0);

  return (
    <div className="space-y-6">
      {/* Tuiles synthétiques globales */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="border-line bg-white shadow-xs">
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted">Ponctualité Globale</p>
              <div className="flex flex-wrap items-baseline gap-x-2 mt-1">
                <span className="text-2xl font-bold text-ink">{avgPonctualite === null ? '—' : `${Math.round(avgPonctualite)}%`}</span>
                <span className="text-xs text-emerald-600 font-medium">à temps</span>
              </div>
            </div>
            <div className="p-2.5 rounded-full bg-emerald-50 text-emerald-600">
              <CheckCircle2 className="size-5" />
            </div>
          </CardContent>
        </Card>

        <Card className="border-line bg-white shadow-xs">
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted">Délai Moyen Réel</p>
              <div className="flex flex-wrap items-baseline gap-x-2 mt-1">
                <span className="text-2xl font-bold text-ink">{avgDelai === null ? '—' : `${avgDelai.toFixed(1)} j`}</span>
                <span className="text-xs text-muted">exécution labo</span>
              </div>
            </div>
            <div className="p-2.5 rounded-full bg-blue-50 text-blue-600">
              <Clock className="size-5" />
            </div>
          </CardContent>
        </Card>

        <Card className="border-line bg-white shadow-xs">
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted">Taux de Retouche</p>
              <div className="flex flex-wrap items-baseline gap-x-2 mt-1">
                <span className="text-2xl font-bold text-ink">{avgRetouche === null ? '—' : `${avgRetouche.toFixed(1)}%`}</span>
                <span className="text-xs text-amber-600 font-medium">réajustements</span>
              </div>
            </div>
            <div className="p-2.5 rounded-full bg-amber-50 text-amber-600">
              <AlertTriangle className="size-5" />
            </div>
          </CardContent>
        </Card>

        <Card className="border-line bg-white shadow-xs">
          <CardContent className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted">Engagements Labos</p>
              <div className="flex flex-wrap items-baseline gap-x-2 mt-1">
                <span className="text-2xl font-bold text-ink">{formatEuro(totalEngage)}</span>
                <span className="text-xs text-muted">{totalCommandes} travaux</span>
              </div>
            </div>
            <div className="p-2.5 rounded-full bg-purple-50 text-purple-600">
              <Euro className="size-5" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tableau détaillé de Notation & Évaluation des Prestataires */}
      <Card className="border-line bg-white shadow-xs">
        <CardContent className="p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Award className="size-5 text-navy" />
            <div>
              <h3 className="text-base font-semibold text-ink">Tableau de Notation & Qualité des Laboratoires</h3>
              <p className="text-xs text-muted">
                Évaluation automatique basée sur le respect des délais, le taux de ponctualité et la fréquence des retouches.
              </p>
            </div>
          </div>

          <div className="overflow-x-auto rounded-md border border-line">
            <table className="w-full text-sm text-left">
              <thead className="bg-bg/60 text-xs text-muted uppercase border-b border-line">
                <tr>
                  <th className="p-3">Laboratoire / Prestataire</th>
                  <th className="p-3 text-center">Score & Évaluation</th>
                  <th className="p-3 text-center">Volume Travaux</th>
                  <th className="p-3 text-center">Taux Ponctualité</th>
                  <th className="p-3 text-center">Délai Moyen Réel</th>
                  <th className="p-3 text-center">Taux Retouche</th>
                  <th className="p-3 text-right">Total Facturé</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line bg-white">
                {stats.map((s) => {
                  const score = s.score_qualite ?? calculateScore(s.taux_ponctualite, s.taux_retouche);
                  // Le backend renvoie 100 % par défaut : rien à noter avant la première livraison.
                  const hasDeliveries = s.total_livrees > 0;
                  return (

                    <tr key={s.prestataire_id} className="hover:bg-bg/40">
                      <td className="p-3">
                        <div className="font-semibold text-ink">{s.prestataire_nom}</div>
                        <div className="text-xs text-muted">ID: #{s.prestataire_id}</div>
                      </td>
                      <td className="p-3 text-center">
                        {hasDeliveries ? getRatingBadge(score) : <span className="text-muted">Pas encore noté</span>}
                      </td>
                      <td className="p-3 text-center font-medium text-ink">
                        {s.total_commandes} travail(x)
                      </td>
                      <td className="p-3 text-center">
                        <span
                          className={`font-semibold ${
                            !hasDeliveries
                              ? 'text-muted'
                              : s.taux_ponctualite >= 90
                              ? 'text-emerald-600'
                              : s.taux_ponctualite >= 75
                              ? 'text-amber-600'
                              : 'text-rose-600'
                          }`}
                        >
                          {hasDeliveries ? `${s.taux_ponctualite}%` : '—'}
                        </span>
                      </td>
                      <td className="p-3 text-center font-medium text-ink">
                        {hasDeliveries ? `${s.delai_moyen_reel} jours` : '—'}
                      </td>
                      <td className="p-3 text-center font-medium text-ink">
                        <span className={s.taux_retouche > 15 ? 'text-amber-600' : 'text-ink'}>
                          {s.total_commandes > 0 ? `${s.taux_retouche}%` : '—'}
                        </span>
                      </td>
                      <td className="p-3 text-right font-medium text-ink">
                        {formatEuro(s.total_engage)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

