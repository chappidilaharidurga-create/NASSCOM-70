import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Trash2 } from 'lucide-react';
import { extractErrorMessage, historyApi } from '@/services/api';
import { useToast } from '@/context/ToastContext';
import type { AnalysisSummary, PaginatedResponse } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/ui/EmptyState';
import { EvidenceStrengthBadge, VerdictBadge } from '@/components/ui/Badges';

export const HistoryPage: React.FC = () => {
  const { showToast } = useToast();
  const [data, setData] = useState<PaginatedResponse<AnalysisSummary> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [modality, setModality] = useState('');
  const [verdict, setVerdict] = useState('');
  const [sort, setSort] = useState('newest');
  const [page, setPage] = useState(1);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await historyApi.list({
        page,
        page_size: 10,
        search: search || undefined,
        modality: modality || undefined,
        verdict: verdict || undefined,
        sort,
      });
      setData(res);
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to load history.'), 'error');
    } finally {
      setLoading(false);
    }
  }, [page, search, modality, verdict, sort, showToast]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleDelete = async (id: string, title: string) => {
    if (!window.confirm(`Delete "${title}" and any associated uploaded media?`)) return;
    try {
      await historyApi.remove(id);
      showToast('Analysis deleted.', 'success');
      void load();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Delete failed.'), 'error');
    }
  };

  return (
    <div className="space-y-5">
      <Card className="p-4">
        <div className="grid gap-3 md:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setPage(1);
                setSearch(e.target.value);
              }}
              placeholder="Search title or text..."
              className="w-full rounded-xl border border-charcoal bg-elevated py-2 pl-9 pr-3 text-sm text-ink focus:border-neon focus:outline-none"
            />
          </div>
          <select
            value={modality}
            onChange={(e) => {
              setPage(1);
              setModality(e.target.value);
            }}
            className="rounded-xl border border-charcoal bg-elevated px-3 py-2 text-sm text-ink focus:border-neon focus:outline-none"
          >
            <option value="">All Modalities</option>
            <option value="text">Text</option>
            <option value="image">Image</option>
            <option value="video">Video</option>
            <option value="audio">Audio</option>
          </select>
          <select
            value={verdict}
            onChange={(e) => {
              setPage(1);
              setVerdict(e.target.value);
            }}
            className="rounded-xl border border-charcoal bg-elevated px-3 py-2 text-sm text-ink focus:border-neon focus:outline-none"
          >
            <option value="">All Verdicts</option>
            <option value="VERIFIED">VERIFIED</option>
            <option value="MISLEADING">MISLEADING</option>
            <option value="UNVERIFIED">UNVERIFIED</option>
            <option value="MIXED">MIXED</option>
          </select>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="rounded-xl border border-charcoal bg-elevated px-3 py-2 text-sm text-ink focus:border-neon focus:outline-none"
          >
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
          </select>
        </div>
      </Card>

      {loading ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-16 w-full" />
          ))}
        </div>
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          title="No matching records"
          description="Try adjusting your filters or run a new verification."
          ctaLabel="Analyze Text"
          ctaTo="/analyze/text"
        />
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-charcoal font-mono text-[10px] uppercase tracking-wider text-muted">
                <th className="px-5 py-3">Title</th>
                <th className="px-4 py-3">Modality</th>
                <th className="px-4 py-3">Verdict</th>
                <th className="px-4 py-3">Evidence</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-charcoal/70">
              {data.items.map((item) => (
                <tr key={item.id} className="transition hover:bg-elevated/40">
                  <td className="px-5 py-3">
                    <Link to={`/results/${item.id}`} className="font-medium text-ink hover:text-neon">
                      {item.title}
                    </Link>
                    {item.is_sample_data && (
                      <span className="ml-2 rounded bg-[#F5B841]/20 px-1.5 py-0.5 font-mono text-[10px] text-[#F5B841]">
                        SAMPLE
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-muted">{item.modality.toUpperCase()}</td>
                  <td className="px-4 py-3"><VerdictBadge verdict={item.verdict} /></td>
                  <td className="px-4 py-3"><EvidenceStrengthBadge strength={item.evidence_strength} /></td>
                  <td className="px-4 py-3 font-mono text-xs text-muted">
                    {new Date(item.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => handleDelete(item.id, item.title)}
                      aria-label={`Delete ${item.title}`}
                      className="rounded-lg p-1.5 text-muted transition hover:bg-[#FF5D6C]/15 hover:text-[#FF5D6C]"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div className="flex items-center justify-between border-t border-charcoal px-5 py-3 text-xs text-muted">
            <span>
              Page {data.page} of {data.total_pages} ({data.total} total)
            </span>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
};
