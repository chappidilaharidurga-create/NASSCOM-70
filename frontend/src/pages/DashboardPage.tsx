import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { FileText, Image, Mic, Plus, Video } from 'lucide-react';
import { historyApi, extractErrorMessage } from '@/services/api';
import type { DashboardStats } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/ui/EmptyState';
import { VerdictBadge } from '@/components/ui/Badges';
import { Button } from '@/components/ui/Button';

const VERDICT_COLORS: Record<string, string> = {
  VERIFIED: '#B6FF4A',
  MISLEADING: '#FF5D6C',
  UNVERIFIED: '#F5B841',
  MIXED: '#35D9FF',
};

export const DashboardPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    historyApi
      .dashboardStats()
      .then(setStats)
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load dashboard metrics.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <Skeleton className="h-72 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <Card>
        <p className="text-sm text-[#FF5D6C]">{error}</p>
      </Card>
    );
  }

  const statCards = [
    { label: 'Total Analyses', value: stats?.total_analyses ?? 0, accent: 'text-ink' },
    { label: 'Verified', value: stats?.verified ?? 0, accent: 'text-neon' },
    { label: 'Misleading', value: stats?.misleading ?? 0, accent: 'text-[#FF5D6C]' },
    { label: 'Unverified', value: stats?.unverified ?? 0, accent: 'text-[#F5B841]' },
    { label: 'Mixed', value: stats?.mixed ?? 0, accent: 'text-cyan' },
    { label: 'Media Analyses', value: stats?.media_analyses ?? 0, accent: 'text-ink' },
  ];

  return (
    <div className="space-y-6">
      {/* Quick actions */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-muted">
          Metrics computed exclusively from your real stored analyses.
        </p>
        <div className="flex flex-wrap gap-2">
          <Link to="/analyze/text"><Button size="sm" icon={<FileText className="h-3.5 w-3.5" />}>Text</Button></Link>
          <Link to="/analyze/image"><Button variant="secondary" size="sm" icon={<Image className="h-3.5 w-3.5" />}>Image</Button></Link>
          <Link to="/analyze/video"><Button variant="secondary" size="sm" icon={<Video className="h-3.5 w-3.5" />}>Video</Button></Link>
          <Link to="/analyze/audio"><Button variant="secondary" size="sm" icon={<Mic className="h-3.5 w-3.5" />}>Audio</Button></Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
        {statCards.map((item, idx) => (
          <motion.div
            key={item.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.04 }}
          >
            <Card className="p-4">
              <div className="font-mono text-[11px] uppercase tracking-wider text-muted">{item.label}</div>
              <div className={`mt-2 text-2xl font-bold ${item.accent}`}>{item.value}</div>
            </Card>
          </motion.div>
        ))}
      </div>

      {!stats || stats.total_analyses === 0 ? (
        <EmptyState
          title="No analyses yet"
          description="Submit text, an image, a video, or an audio clip to generate your first evidence-based verification report."
          ctaLabel="Start Text Analysis"
          ctaTo="/analyze/text"
          icon={<Plus className="h-6 w-6" />}
        />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <h2 className="mb-4 text-sm font-semibold text-ink">Daily Analysis Trend</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={stats.daily_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#252525" />
                    <XAxis dataKey="date" stroke="#9A9F9A" fontSize={11} />
                    <YAxis stroke="#9A9F9A" fontSize={11} allowDecimals={false} />
                    <Tooltip contentStyle={{ background: '#111111', border: '1px solid #252525', borderRadius: 12 }} />
                    <Area type="monotone" dataKey="count" stroke="#35D9FF" fill="#35D9FF" fillOpacity={0.14} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card>
              <h2 className="mb-4 text-sm font-semibold text-ink">Verdict Distribution</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.verdict_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#252525" />
                    <XAxis dataKey="name" stroke="#9A9F9A" fontSize={11} />
                    <YAxis stroke="#9A9F9A" fontSize={11} allowDecimals={false} />
                    <Tooltip contentStyle={{ background: '#111111', border: '1px solid #252525', borderRadius: 12 }} />
                    <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                      {stats.verdict_distribution.map((entry) => (
                        <Cell key={entry.name} fill={VERDICT_COLORS[entry.name || ''] || '#9A9F9A'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <Card>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-ink">Recent Activity</h2>
              <Link to="/history" className="text-xs font-medium text-cyan hover:underline">
                View all
              </Link>
            </div>
            <div className="divide-y divide-charcoal">
              {stats.recent_activity.map((item) => (
                <Link
                  key={item.id}
                  to={`/results/${item.id}`}
                  className="flex flex-wrap items-center justify-between gap-3 py-3 transition hover:bg-elevated/50 px-2 rounded-lg"
                >
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium text-ink">{item.title}</div>
                    <div className="font-mono text-[11px] text-muted">
                      {item.modality.toUpperCase()} · {new Date(item.created_at).toLocaleString()}
                    </div>
                  </div>
                  <VerdictBadge verdict={item.verdict} />
                </Link>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
};
