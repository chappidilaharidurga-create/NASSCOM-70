import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { FileText, SearchCheck } from 'lucide-react';
import { analysisApi, extractErrorMessage } from '@/services/api';
import { useToast } from '@/context/ToastContext';
import type { LanguageOption } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

const textSchema = z.object({
  title: z.string().max(200).optional(),
  text: z.string().min(10, 'Enter at least 10 characters to verify.').max(25000),
  language: z.enum(['auto', 'en', 'te', 'hi']),
  context: z.string().max(2000).optional(),
  source_url: z.string().max(1024).optional(),
});

type TextValues = z.infer<typeof textSchema>;

export const TextAnalysisPage: React.FC = () => {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<TextValues>({
    resolver: zodResolver(textSchema),
    defaultValues: { language: 'auto', text: '' },
  });

  const charCount = (watch('text') || '').length;

  const onSubmit = async (values: TextValues) => {
    setError(null);
    try {
      const result = await analysisApi.analyzeText({
        title: values.title || undefined,
        text: values.text,
        language: values.language as LanguageOption,
        context: values.context || undefined,
        source_url: values.source_url || undefined,
      });
      showToast('Text verification complete.', 'success');
      navigate(`/results/${result.id}`);
    } catch (err) {
      const msg = extractErrorMessage(err, 'Text analysis failed.');
      setError(msg);
      showToast(msg, 'error');
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-start gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-neon/30 bg-neon/10 text-neon">
          <FileText className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-ink">Text Claim Verification</h2>
          <p className="text-sm text-muted">
            Paste an article excerpt, social media post, forwarded message, or factual claim.
            TRUTHGUARD AI extracts atomic claims and checks configured evidence sources.
          </p>
        </div>
      </div>

      <Card>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
          {error && (
            <div role="alert" className="rounded-xl border border-[#FF5D6C]/40 bg-[#FF5D6C]/10 p-3 text-xs text-[#FF5D6C]">
              {error}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="title" className="mb-1.5 block text-xs font-medium text-muted">Title (optional)</label>
              <input
                id="title"
                type="text"
                {...register('title')}
                placeholder="e.g., Viral health claim forwarded on WhatsApp"
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="language" className="mb-1.5 block text-xs font-medium text-muted">Language</label>
              <select
                id="language"
                {...register('language')}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              >
                <option value="auto">Auto-detect</option>
                <option value="en">English</option>
                <option value="te">Telugu (తెలుగు)</option>
                <option value="hi">Hindi (हिन्दी)</option>
              </select>
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label htmlFor="text" className="text-xs font-medium text-muted">Content to Verify *</label>
              <span className="font-mono text-[11px] text-muted">{charCount} / 25,000</span>
            </div>
            <textarea
              id="text"
              rows={8}
              {...register('text')}
              placeholder="Paste factual statements, news excerpts, or claims here (minimum 10 characters)..."
              className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-3 text-sm leading-relaxed text-ink focus:border-neon focus:outline-none"
            />
            {errors.text && <p className="mt-1 text-xs text-[#FF5D6C]">{errors.text.message}</p>}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="context" className="mb-1.5 block text-xs font-medium text-muted">Additional Context (optional)</label>
              <input
                id="context"
                type="text"
                {...register('context')}
                placeholder="Where was this shared or what prompted the check?"
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="source_url" className="mb-1.5 block text-xs font-medium text-muted">Original Source URL (optional)</label>
              <input
                id="source_url"
                type="url"
                {...register('source_url')}
                placeholder="https://..."
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>
          </div>

          <p className="rounded-xl border border-charcoal bg-void/60 px-3.5 py-2.5 text-xs text-muted">
            Privacy note: Submitted text is stored in your account history so you can review and
            export PDF reports. If no external evidence search provider is configured, the system
            will transparently return <span className="font-mono text-[#F5B841]">UNVERIFIED</span> rather than inventing sources.
          </p>

          <div className="flex justify-end">
            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={isSubmitting}
              icon={<SearchCheck className="h-4 w-4" />}
            >
              {isSubmitting ? 'Verifying Claims…' : 'Verify Text'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};
