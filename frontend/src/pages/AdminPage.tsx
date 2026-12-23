import React, { useEffect, useState } from 'react';
import { adminApi, extractErrorMessage } from '@/services/api';
import type { AdminOverview } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';

export const AdminPage: React.FC = () => {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    adminApi
      .overview()
      .then(setData)
      .catch((err) => setError(extractErrorMessage(err, 'Admin overview unavailable.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Skeleton className="h-72 w-full" />;
  if (error || !data) return <Card><p className="text-sm text-[#FF5D6C]">{error}</p></Card>;

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-cyan/30 bg-cyan/5 px-4 py-2.5 text-xs text-cyan">
        {data.privacy_policy_note}
      </div>

      <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
        {Object.entries(data.metrics).map(([k, v]) => (
          <Card key={k} className="p-4">
            <div className="font-mono text-[10px] uppercase text-muted">{k.replace(/_/g, ' ')}</div>
            <div className="mt-1 text-2xl font-bold text-ink">{v}</div>
          </Card>
        ))}
      </div>

      <Card>
        <h2 className="mb-3 text-sm font-semibold text-ink">Provider Configuration Health (No Secrets Exposed)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-charcoal font-mono text-[10px] uppercase text-muted">
                <th className="py-2 pr-4">Service</th>
                <th className="py-2 pr-4">Provider</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-charcoal/60">
              {data.providers.map((p) => (
                <tr key={p.service}>
                  <td className="py-2.5 pr-4 font-medium text-ink">{p.service}</td>
                  <td className="py-2.5 pr-4 font-mono text-muted">{p.provider}</td>
                  <td className="py-2.5 font-mono text-xs text-cyan">{p.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <h2 className="mb-3 text-sm font-semibold text-ink">Recent Feedback ({data.recent_feedback.length})</h2>
        {data.recent_feedback.length === 0 ? (
          <p className="text-xs text-muted">No feedback submitted yet.</p>
        ) : (
          <div className="divide-y divide-charcoal/60 text-xs">
            {data.recent_feedback.map((f) => (
              <div key={f.id} className="flex items-center justify-between py-2.5">
                <span className="text-muted">{f.comment || 'No comment'}</span>
                <span className={f.helpful ? 'font-mono text-neon' : 'font-mono text-[#FF5D6C]'}>
                  {f.helpful ? 'HELPFUL' : 'NEEDS WORK'}
                </span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
