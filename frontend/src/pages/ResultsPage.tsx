import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowLeft,
  Download,
  ExternalLink,
  Info,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-react';
import { extractErrorMessage, historyApi, reportApi } from '@/services/api';
import { useToast } from '@/context/ToastContext';
import type { AnalysisDetail } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Skeleton } from '@/components/ui/Skeleton';
import {
  EvidenceStrengthBadge,
  ServiceStatusBadge,
  VerdictBadge,
} from '@/components/ui/Badges';

export const ResultsPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { showToast } = useToast();

  const [record, setRecord] = useState<AnalysisDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [comment, setComment] = useState('');
  const [feedbackSent, setFeedbackSent] = useState(false);

  useEffect(() => {
    if (!id) return;
    historyApi
      .get(id)
      .then(setRecord)
      .catch((err) => setError(extractErrorMessage(err, 'Could not load analysis report.')))
      .finally(() => setLoading(false));
  }, [id]);

  const sendFeedback = async (helpful: boolean) => {
    if (!record) return;
    try {
      await reportApi.submitFeedback({
        analysis_id: record.id,
        helpful,
        comment: comment.trim() || undefined,
      });
      setFeedbackSent(true);
      showToast('Thank you for your feedback.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not submit feedback.'), 'error');
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-44 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !record) {
    return (
      <Card>
        <p className="text-sm text-[#FF5D6C]">{error || 'Analysis record not found.'}</p>
        <Link to="/history" className="mt-4 inline-block">
          <Button variant="secondary" size="sm">Back to History</Button>
        </Link>
      </Card>
    );
  }

  const confidenceText =
    record.model_confidence !== null && record.model_confidence !== undefined
      ? `${(record.model_confidence * 100).toFixed(1)}%`
      : 'Not provided';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/history" className="inline-flex items-center gap-1.5 text-xs font-medium text-muted hover:text-ink">
          <ArrowLeft className="h-4 w-4" /> Back to History
        </Link>
        <a href={reportApi.downloadPdfUrl(record.id)} target="_blank" rel="noopener noreferrer">
          <Button variant="secondary" size="sm" icon={<Download className="h-4 w-4" />}>
            Download PDF Report
          </Button>
        </a>
      </div>

      {record.is_sample_data && (
        <div className="rounded-xl border border-[#F5B841]/50 bg-[#F5B841]/10 px-4 py-2.5 font-mono text-xs font-medium text-[#F5B841]">
          SAMPLE DATA — NOT A REAL ANALYSIS
        </div>
      )}

      {/* Verdict Summary Header */}
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <Card className="p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0 flex-1">
              <div className="mb-2 font-mono text-[11px] uppercase tracking-wider text-muted">
                {record.modality.toUpperCase()} · {new Date(record.created_at).toLocaleString()}
                {record.processing_duration_ms !== null && record.processing_duration_ms !== undefined
                  ? ` · ${record.processing_duration_ms} ms`
                  : ''}
              </div>
              <h2 className="text-2xl font-bold text-ink">{record.title}</h2>
              <p className="mt-2 text-sm text-muted">{record.summary}</p>
              {record.explanation && (
                <p className="mt-2 text-sm leading-relaxed text-ink/90">{record.explanation}</p>
              )}
            </div>
            <VerdictBadge verdict={record.verdict} size="lg" />
          </div>

          <div className="mt-6 grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-charcoal bg-void/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted">Model Confidence</div>
              <div className="mt-1 text-base font-semibold text-ink">{confidenceText}</div>
            </div>
            <div className="rounded-xl border border-charcoal bg-void/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted">Evidence Strength</div>
              <div className="mt-1"><EvidenceStrengthBadge strength={record.evidence_strength} /></div>
            </div>
            <div className="rounded-xl border border-charcoal bg-void/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted">Language Detected</div>
              <div className="mt-1 font-mono text-sm text-cyan">{record.language_detected || 'unknown'}</div>
            </div>
            <div className="rounded-xl border border-charcoal bg-void/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted">Pipeline Status</div>
              <div className="mt-1 font-mono text-sm text-ink">{record.status}</div>
            </div>
          </div>
        </Card>
      </motion.div>

      {/* Credibility factors */}
      {record.credibility_factors_json.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-ink">Source Credibility Factors</h3>
          <div className="grid gap-3 sm:grid-cols-3">
            {record.credibility_factors_json.map((f, i) => (
              <div key={i} className="rounded-xl border border-charcoal bg-elevated p-3.5">
                <div className="text-xs font-medium text-ink">{f.factor}</div>
                <div className="mt-1 font-mono text-sm text-cyan">{f.value}</div>
                {f.note && <p className="mt-1 text-[11px] text-muted">{f.note}</p>}
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Extracted claims & evidence */}
      <Card>
        <h3 className="mb-4 text-sm font-semibold text-ink">
          Extracted Claims & Retrieved Evidence ({record.claims.length})
        </h3>
        {record.claims.length === 0 ? (
          <p className="text-sm text-muted">No verifiable claims were extracted for this record.</p>
        ) : (
          <div className="space-y-4">
            {record.claims.map((claim) => {
              const supporting = claim.evidence_sources.filter((e) => e.stance === 'SUPPORTING');
              const contradicting = claim.evidence_sources.filter((e) =>
                ['CONTRADICTING', 'QUALIFYING'].includes(e.stance)
              );
              const neutral = claim.evidence_sources.filter((e) => e.stance === 'NEUTRAL');
              return (
                <div key={claim.id} className="rounded-xl border border-charcoal bg-void/50 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex-1">
                      <span className="font-mono text-[10px] uppercase text-muted">
                        Claim #{claim.claim_index + 1} · {claim.verifiability}
                      </span>
                      <p className="mt-1 text-sm font-medium text-ink">{claim.original_text}</p>
                    </div>
                    <VerdictBadge verdict={claim.verification?.verdict} />
                  </div>
                  {claim.verification?.rationale && (
                    <p className="mt-2 text-xs text-muted">{claim.verification.rationale}</p>
                  )}

                  {claim.evidence_sources.length === 0 ? (
                    <div className="mt-3 rounded-lg border border-dashed border-charcoal p-3 text-xs text-muted">
                      No reliable sources found.
                    </div>
                  ) : (
                    <div className="mt-3 grid gap-3 md:grid-cols-2">
                      {supporting.length > 0 && (
                        <div className="space-y-2">
                          <div className="font-mono text-[10px] uppercase text-neon">Supporting Evidence</div>
                          {supporting.map((src) => (
                            <EvidenceCard key={src.id} src={src} />
                          ))}
                        </div>
                      )}
                      {contradicting.length > 0 && (
                        <div className="space-y-2">
                          <div className="font-mono text-[10px] uppercase text-[#FF5D6C]">Contradicting / Qualifying</div>
                          {contradicting.map((src) => (
                            <EvidenceCard key={src.id} src={src} />
                          ))}
                        </div>
                      )}
                      {neutral.length > 0 && (
                        <div className="space-y-2 md:col-span-2">
                          <div className="font-mono text-[10px] uppercase text-muted">Related Sources (Neutral Stance)</div>
                          <div className="grid gap-2 md:grid-cols-2">
                            {neutral.map((src) => (
                              <EvidenceCard key={src.id} src={src} />
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      {/* Media findings / transcript / OCR */}
      {record.extracted_text && record.modality !== 'text' && (
        <Card>
          <h3 className="mb-2 text-sm font-semibold text-ink">
            {record.modality === 'image' ? 'OCR Extracted Text' : 'Transcript'}
          </h3>
          <pre className="whitespace-pre-wrap rounded-xl border border-charcoal bg-void/60 p-4 font-mono text-xs text-muted">
            {record.extracted_text}
          </pre>
        </Card>
      )}

      {/* Service run audit */}
      <Card>
        <h3 className="mb-3 text-sm font-semibold text-ink">Services Run & Availability</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-charcoal font-mono text-[10px] uppercase text-muted">
                <th className="py-2 pr-4">Service</th>
                <th className="py-2 pr-4">Provider</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Detail</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-charcoal/60">
              {record.service_runs.map((run) => (
                <tr key={run.id}>
                  <td className="py-2.5 pr-4 font-medium text-ink">{run.service_name}</td>
                  <td className="py-2.5 pr-4 font-mono text-muted">{run.provider_name}</td>
                  <td className="py-2.5 pr-4"><ServiceStatusBadge status={run.status} /></td>
                  <td className="py-2.5 text-muted">{run.detail || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Limitations */}
      {record.limitations_json.length > 0 && (
        <Card className="border-[#F5B841]/25 bg-[#F5B841]/5">
          <div className="flex items-start gap-2.5">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#F5B841]" />
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-[#F5B841]">Limitations & Transparency</h3>
              <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-muted">
                {record.limitations_json.map((l, i) => (
                  <li key={i}>{l}</li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      )}

      {/* Feedback */}
      <Card>
        <h3 className="text-sm font-semibold text-ink">Was this report helpful?</h3>
        {feedbackSent ? (
          <p className="mt-2 text-xs text-neon">Feedback recorded. Thank you for helping improve verification quality.</p>
        ) : (
          <div className="mt-3 space-y-3">
            <input
              type="text"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Optional comment..."
              className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2 text-xs text-ink focus:border-neon focus:outline-none"
            />
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" icon={<ThumbsUp className="h-3.5 w-3.5" />} onClick={() => sendFeedback(true)}>
                Helpful
              </Button>
              <Button size="sm" variant="ghost" icon={<ThumbsDown className="h-3.5 w-3.5" />} onClick={() => sendFeedback(false)}>
                Needs Improvement
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
};

const EvidenceCard: React.FC<{ src: AnalysisDetail['claims'][number]['evidence_sources'][number] }> = ({ src }) => (
  <div className="rounded-lg border border-charcoal bg-surface p-3 text-xs">
    <div className="flex items-start justify-between gap-2">
      <a
        href={src.url}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-1 font-medium text-cyan hover:underline"
      >
        <span className="line-clamp-1">{src.title}</span>
        <ExternalLink className="h-3 w-3 shrink-0" />
      </a>
      <span className="shrink-0 rounded bg-elevated px-1.5 py-0.5 font-mono text-[10px] text-muted">
        {src.source_type}
      </span>
    </div>
    <p className="mt-1.5 line-clamp-3 text-muted">{src.excerpt}</p>
    <div className="mt-2 font-mono text-[10px] text-muted/80">
      {src.publisher || 'Unknown publisher'}
      {src.published_at ? ` · ${src.published_at}` : ''}
    </div>
  </div>
);
