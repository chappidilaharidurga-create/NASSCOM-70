import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { extractErrorMessage, historyApi } from '@/services/api';
import type { AnalyticsData } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/ui/EmptyState';

const COLORS = ['#B6FF4A', '#FF5D6C', '#F5B841', '#35D9FF'];

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [windowMode, setWindowMode] = useState<'daily' | 'weekly' | 'monthly'>('daily');

  useEffect(() => {
    historyApi
      .analytics()
      .then(setData)
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load analytics.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="grid gap-6 lg:grid-cols-2">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-72 w-full" />
        ))}
      </div>
    );
  }

  if (error) {
    return <Card><p className="text-sm text-[#FF5D6C]">{error}</p></Card>;
  }

  if (!data || data.total_analyses === 0) {
    return (
      <EmptyState
        title="Not enough data for analytics"
        description="Complete at least one real analysis to visualize trends, verdict distribution, and evidence strength."
        ctaLabel="Run First Analysis"
        ctaTo="/analyze/text"
      />
    );
  }

  const trendSeries =
    windowMode === 'daily'
      ? data.daily_trend
      : windowMode === 'weekly'
        ? data.weekly_trend
        : data.monthly_trend;

  return (
    <div className="space-y-6">
      <Card className="border-charcoal bg-void/60 p-4 text-xs text-muted">
        {data.evaluation_note}
      </Card>

      <Card>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-ink">Verification Volume Trend</h2>
          <div className="flex gap-1 rounded-xl border border-charcoal bg-elevated p-1 text-xs">
            {(['daily', 'weekly', 'monthly'] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setWindowMode(m)}
                className={`rounded-lg px-3 py-1 capitalize transition ${
                  windowMode === m ? 'bg-neon text-void font-semibold' : 'text-muted hover:text-ink'
                }`}
              >
                {m}
              </button>
            ))}
          </div>
        </div>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trendSeries}>
              <CartesianGrid strokeDasharray="3 3" stroke="#252525" />
              <XAxis dataKey="period" stroke="#9A9F9A" fontSize={11} />
              <YAxis stroke="#9A9F9A" fontSize={11} allowDecimals={false} />
              <Tooltip contentStyle={{ background: '#111111', border: '1px solid #252525', borderRadius: 12 }} />
              <Line type="monotone" dataKey="count" stroke="#B6FF4A" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        <ChartBarCard title="Verdict Distribution" data={data.verdict_distribution} />
        <ChartBarCard title="Modality Distribution" data={data.modality_distribution} />
        <ChartBarCard title="Evidence Strength" data={data.evidence_strength_distribution} />
      </div>
    </div>
  );
};

const ChartBarCard: React.FC<{ title: string; data: AnalyticsData['verdict_distribution'] }> = ({
  title,
  data,
}) => (
  <Card>
    <h3 className="mb-4 text-sm font-semibold text-ink">{title}</h3>
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#252525" />
          <XAxis dataKey="name" stroke="#9A9F9A" fontSize={10} />
          <YAxis stroke="#9A9F9A" fontSize={11} allowDecimals={false} />
          <Tooltip contentStyle={{ background: '#111111', border: '1px solid #252525', borderRadius: 12 }} />
          <Bar dataKey="value" radius={[6, 6, 0, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  </Card>
);
