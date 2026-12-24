import { useState } from 'react';
import {
  Activity,
  Banknote,
  FileStack,
  Hourglass,
  TrendingDown,
  TrendingUp,
  UserX,
  Wallet,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { DateRangeFilter } from '@/components/common/DateRangeFilter';
import { humanizeError } from '@/lib/errors';
import { fmtDevise, humanize, isoToFrDateTime, monthRange } from '@/lib/format';
import { Montant } from '@/components/common/Montant';
import { useDashboard } from '@/hooks/dashboard';
import type { DocTypeCount, Kpis, DelaiPoseBreakdown } from '@/api/types';

/** Carte KPI exécutive avec valeur principale + sous-texte contextuel. */
function ExecutiveKpiTile({
  label,
  value,
  subtext,
  icon: Icon,
  valueClass,
}: {
  label: string;
  value: string;
  subtext?: string;
  icon: LucideIcon;
  valueClass?: string;
}) {
  return (
    <div className="rounded-xl border border-line bg-white p-4 shadow-2xs">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-medium text-muted">{label}</p>
        <div className="p-1.5 rounded-lg bg-navy/5 text-navy">
          <Icon className="size-4 shrink-0" />
        </div>
      </div>
      <p className={`mt-1.5 text-2xl font-bold tabular-nums ${valueClass ?? 'text-ink'}`}>
        {value}
      </p>
      {subtext && <p className="mt-1 text-xs text-muted font-medium truncate">{subtext}</p>}
    </div>
  );
}

/** Petit anneau SVG (donut) à deux segments, sans librairie de graphes. */
function Donut({ a, b, colorA, colorB }: { a: number; b: number; colorA: string; colorB: string }) {
  const r = 42;
  const c = 2 * Math.PI * r;
  const total = a + b;
  const fracA = total > 0 ? a / total : 0;
  const lenA = c * fracA;
  return (
    <svg viewBox="0 0 120 120" className="size-28 shrink-0 -rotate-90">
      <circle cx="60" cy="60" r={r} fill="none" stroke="var(--color-line)" strokeWidth="14" />
      {total > 0 && (
        <>
          <circle
            cx="60"
            cy="60"
            r={r}
            fill="none"
            stroke={colorB}
            strokeWidth="14"
            strokeDasharray={`${c} ${c}`}
          />
          <circle
            cx="60"
            cy="60"
            r={r}
            fill="none"
            stroke={colorA}
            strokeWidth="14"
            strokeDasharray={`${lenA} ${c - lenA}`}
            strokeLinecap="butt"
          />
        </>
      )}
    </svg>
  );
}

/** Ligne de légende d'un donut : pastille + libellé + montant + part. */
function LegendRow({
  color,
  label,
  amount,
  total,
}: {
  color: string;
  label: string;
  amount: number;
  total: number;
}) {
  const pct = total > 0 ? Math.round((amount / total) * 100) : 0;
  return (
    <div className="flex items-center gap-2 text-sm">
      <span className="size-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
      <span className="text-muted">{label}</span>
      <Montant value={amount} tone="ink" className="ml-auto" />
      <span className="w-10 text-right tabular-nums text-xs text-muted">{pct}%</span>
    </div>
  );
}

/** Ligne de légende pour les nombres d'entités (ex: patients, documents). */
function LegendCountRow({
  color,
  label,
  count,
  total,
}: {
  color: string;
  label: string;
  count: number;
  total?: number;
}) {
  const pct = total && total > 0 ? Math.round((count / total) * 100) : 0;
  return (
    <div className="flex items-center gap-2 text-sm">
      <span className="size-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
      <span className="text-muted">{label}</span>
      <div className="ml-auto flex items-center gap-2">
        <span className="font-semibold text-ink tabular-nums">{count}</span>
        {total !== undefined && <span className="w-10 text-right tabular-nums text-xs text-muted">{pct}%</span>}
      </div>
    </div>
  );
}

/** Carte « balance » : un donut à deux parts + légende. */
function BalanceCard({
  title,
  donut,
  children,
}: {
  title: string;
  donut: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-[var(--radius)] border border-line bg-white p-5">
      <h2 className="text-sm font-semibold text-ink">{title}</h2>
      <div className="mt-3 flex items-center gap-5">
        {donut}
        <div className="flex-1 space-y-2">{children}</div>
      </div>
    </div>
  );
}

const NAVY = 'var(--color-navy)';
const GREEN = 'var(--color-green)';
const TEAL = 'var(--color-teal-dark)';
const AMBER = 'var(--color-amber)';

export function TableauDeBord() {
  const [range, setRange] = useState(() => monthRange());
  const q = useDashboard(range.from, range.to);

  const kpis: Kpis | undefined = q.data?.kpis;
  const docs: DocTypeCount[] = q.data?.documents_by_type ?? [];
  const activity = q.data?.recent_activity ?? [];

  return (
    <div className="mx-auto max-w-6xl p-8">
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-ink">Tableau de bord</h1>
          <p className="mt-1 text-sm text-muted">
            Vue d'ensemble de l'activité et des finances sur la période choisie.
          </p>
        </div>
        <DateRangeFilter from={range.from} to={range.to} onChange={(r) => setRange(r)} />
      </header>

      {q.isLoading && <p className="text-sm text-muted">Chargement…</p>}
      {q.isError && <p className="text-sm text-red">{humanizeError(q.error)}</p>}

      {kpis && (
        <div className="space-y-6">
          {/* Grille de KPI essentiels (4 cartes exécutives) */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <ExecutiveKpiTile
              label="CA encaissé"
              value={fmtDevise(kpis.ca_encaisse)}
              subtext={`${kpis.nb_paiements_encaisses} encaissement${kpis.nb_paiements_encaisses > 1 ? 's' : ''}`}
              icon={Banknote}
            />
            <ExecutiveKpiTile
              label="Encours à recouvrer"
              value={fmtDevise(kpis.encours)}
              subtext={`${kpis.nb_patients_impayes} patient${kpis.nb_patients_impayes > 1 ? 's' : ''} avec impayés`}
              icon={Wallet}
              valueClass={kpis.encours > 0 ? 'text-amber' : 'text-ink'}
            />
            <ExecutiveKpiTile
              label="Dépenses réglées"
              value={fmtDevise(kpis.depenses_reglees)}
              subtext={`Dette fournisseurs : ${fmtDevise(kpis.dette_fournisseurs)}`}
              icon={TrendingDown}
            />
            <ExecutiveKpiTile
              label="Solde net"
              value={fmtDevise(kpis.solde_net)}
              subtext="Recettes - Dépenses"
              icon={kpis.solde_net >= 0 ? TrendingUp : TrendingDown}
              valueClass={kpis.solde_net >= 0 ? 'text-green' : 'text-red'}
            />
          </div>

          {/* Grille de Graphiques de Synthèse (Donuts & Chartings fusionnés) */}
          <div className="grid gap-4 lg:grid-cols-2">
            <BalanceCard
              title="Trésorerie & Recouvrement"
              donut={<Donut a={kpis.ca_encaisse} b={kpis.encours} colorA={GREEN} colorB={AMBER} />}
            >
              <LegendRow
                color={GREEN}
                label="Encaissé"
                amount={kpis.ca_encaisse}
                total={kpis.ca_encaisse + kpis.encours}
              />
              <LegendRow
                color={AMBER}
                label="À recouvrer"
                amount={kpis.encours}
                total={kpis.ca_encaisse + kpis.encours}
              />
            </BalanceCard>

            <BalanceCard
              title="Entrées / Sorties"
              donut={
                <Donut a={kpis.ca_encaisse} b={kpis.depenses_reglees} colorA={NAVY} colorB={TEAL} />
              }
            >
              <LegendRow
                color={NAVY}
                label="Entrées"
                amount={kpis.ca_encaisse}
                total={kpis.ca_encaisse + kpis.depenses_reglees}
              />
              <LegendRow
                color={TEAL}
                label="Sorties"
                amount={kpis.depenses_reglees}
                total={kpis.ca_encaisse + kpis.depenses_reglees}
              />
              <div className="mt-1 flex items-center justify-between border-t border-line pt-2 text-sm">
                <span className="text-muted font-medium">Solde net</span>
                <span
                  className={`tabular-nums font-semibold ${
                    kpis.solde_net >= 0 ? 'text-green' : 'text-red'
                  }`}
                >
                  {fmtDevise(kpis.solde_net)}
                </span>
              </div>
            </BalanceCard>

            {/* Fusion : Charting Patientèle (Nouveaux Patients + Total Patients + Impayés) */}
            <BalanceCard
              title="Patientèle & Acquisitions"
              donut={
                <Donut
                  a={kpis.nb_nouveaux_patients}
                  b={Math.max(0, kpis.nb_patients - kpis.nb_nouveaux_patients)}
                  colorA={NAVY}
                  colorB="var(--color-line)"
                />
              }
            >
              <LegendCountRow
                color={NAVY}
                label="Nouveaux patients (période)"
                count={kpis.nb_nouveaux_patients}
                total={kpis.nb_patients}
              />
              <LegendCountRow
                color="var(--color-line)"
                label="Patients antérieurs"
                count={Math.max(0, kpis.nb_patients - kpis.nb_nouveaux_patients)}
                total={kpis.nb_patients}
              />
              <div className="mt-2 flex items-center justify-between border-t border-line pt-2 text-xs">
                <span className="text-muted font-medium">Total patientèle : <strong className="text-ink font-semibold">{kpis.nb_patients}</strong></span>
                {kpis.nb_patients_impayes > 0 ? (
                  <span className="inline-flex items-center gap-1 font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                    <UserX className="size-3" /> {kpis.nb_patients_impayes} avec impayés
                  </span>
                ) : (
                  <span className="text-emerald-700 font-medium bg-emerald-50 px-2 py-0.5 rounded">À jour</span>
                )}
              </div>
            </BalanceCard>

            {/* Fusion : Charting Documents & Envois */}
            <BalanceCard
              title="Documents & Envois"
              donut={
                <Donut
                  a={kpis.nb_envoyes}
                  b={kpis.nb_brouillons}
                  colorA={TEAL}
                  colorB={AMBER}
                />
              }
            >
              <LegendCountRow
                color={TEAL}
                label="Envoyés (Mail/WhatsApp)"
                count={kpis.nb_envoyes}
                total={kpis.nb_documents}
              />
              <LegendCountRow
                color={AMBER}
                label="Brouillons"
                count={kpis.nb_brouillons}
                total={kpis.nb_documents}
              />
              <div className="mt-2 flex items-center justify-between border-t border-line pt-2 text-xs">
                <span className="text-muted font-medium">Total créés : <strong className="text-ink font-semibold">{kpis.nb_documents}</strong></span>
              </div>
            </BalanceCard>
          </div>

          {/* Suivi du délai Réception -> Pose Cabinet */}
          {q.data?.delai_pose && (
            <div className="rounded-[var(--radius)] border border-line bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-lg bg-navy/5 text-navy">
                    <Hourglass className="size-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-semibold text-ink">
                      Délai moyen Cabinet (Réception → Pose en bouche)
                    </h2>
                    <p className="text-xs text-muted">
                      Moyenne du temps entre la livraison par le laboratoire et la pose effective sur le patient.
                    </p>
                  </div>
                </div>
                <div className="flex items-baseline gap-2 bg-bg px-3 py-1.5 rounded-md border border-line">
                  <span className="text-xl font-bold text-navy">
                    {q.data.delai_pose.delai_moyen_global} j
                  </span>
                  <span className="text-xs text-muted">
                    ({q.data.delai_pose.total_posees} prothèse{q.data.delai_pose.total_posees > 1 ? 's' : ''} posée{q.data.delai_pose.total_posees > 1 ? 's' : ''})
                  </span>
                </div>
              </div>

              {q.data.delai_pose.breakdown_mensuel.length > 0 ? (
                <div className="mt-4 pt-2 border-t border-line">
                  <p className="text-xs font-medium text-muted mb-3">Évolution mensuelle du délai moyen (en jours)</p>
                  <div className="flex items-end gap-3 h-32 pt-6 pb-2 px-2 overflow-x-auto">
                    {q.data.delai_pose.breakdown_mensuel.map((item: DelaiPoseBreakdown) => {
                      const maxVal = Math.max(
                        ...q.data!.delai_pose!.breakdown_mensuel.map((b: DelaiPoseBreakdown) => b.delai_moyen),
                        1
                      );
                      const barHeight = Math.max(Math.round((item.delai_moyen / maxVal) * 80), 8);
                      return (
                        <div key={item.mois} className="flex flex-col items-center gap-1.5 flex-1 min-w-[48px]">
                          <span className="text-[11px] font-semibold text-ink tabular-nums">
                            {item.delai_moyen}j
                          </span>
                          <div className="w-full bg-navy/10 rounded-t-sm flex items-end justify-center h-20 relative group">
                            <div
                              className="w-full bg-navy rounded-t-sm transition-all group-hover:bg-navy/80"
                              style={{ height: `${barHeight}px` }}
                            />
                            <div className="absolute bottom-full mb-1 hidden group-hover:block bg-ink text-white text-[10px] rounded px-1.5 py-0.5 whitespace-nowrap z-10">
                              {item.total} pose(s)
                            </div>
                          </div>
                          <span className="text-[10px] text-muted truncate max-w-full">
                            {item.mois}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-muted italic mt-2">
                  Aucune prothèse marquée comme posée sur cette période pour calculer le graphique.
                </p>
              )}
            </div>
          )}

          {/* Répartition des documents + Activité récente */}
          <div className="grid gap-3 lg:grid-cols-2">
            <div className="rounded-[var(--radius)] border border-line bg-white p-5">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-ink">
                <FileStack className="size-4 text-navy" />
                Répartition des documents
              </h2>
              {docs.length === 0 ? (
                <p className="text-sm text-muted">Aucun document sur la période.</p>
              ) : (
                <ul className="divide-y divide-line">
                  {docs.map((d) => (
                    <li key={d.type} className="flex items-center justify-between py-2 text-sm">
                      <span className="text-ink">{humanize(d.type)}</span>
                      <span className="tabular-nums font-medium text-ink">{d.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-[var(--radius)] border border-line bg-white p-5">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-ink">
                <Activity className="size-4 text-navy" />
                Activité récente
              </h2>
              {activity.length === 0 ? (
                <p className="text-sm text-muted">Aucune activité.</p>
              ) : (
                <ul className="divide-y divide-line">
                  {activity.map((a, i) => (
                    <li key={i} className="py-2">
                      <div className="flex items-baseline justify-between gap-3">
                        <span className="text-sm text-ink">{humanize(a.action)}</span>
                        <span className="shrink-0 text-xs text-muted">{isoToFrDateTime(a.ts)}</span>
                      </div>
                      {summarizeDetail(a.detail) && (
                        <p className="mt-0.5 truncate text-xs text-muted">
                          {summarizeDetail(a.detail)}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {q.data && (
        <p className="mt-6 inline-flex items-center gap-1.5 text-xs text-muted">
          <Hourglass className="size-3.5" />
          Période du {range.from} au {range.to}.
        </p>
      )}
    </div>
  );
}

/** Résumé court et discret d'un `detail` d'audit (objet non nul uniquement). */
function summarizeDetail(detail: unknown): string {
  if (!detail || typeof detail !== 'object') return '';
  const entries = Object.entries(detail as Record<string, unknown>)
    .filter(([, v]) => v !== null && v !== undefined && typeof v !== 'object')
    .slice(0, 3)
    .map(([k, v]) => `${humanize(k)} : ${String(v)}`);
  if (entries.length > 0) return entries.join(' · ');
  const json = JSON.stringify(detail);
  return json.length > 120 ? `${json.slice(0, 117)}…` : json;
}
