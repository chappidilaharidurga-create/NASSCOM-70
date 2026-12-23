import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Image, Loader2, Mic, UploadCloud, Video } from 'lucide-react';
import { analysisApi, extractErrorMessage } from '@/services/api';
import { useToast } from '@/context/ToastContext';
import type { AnalysisStatusResponse, LanguageOption } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

interface MediaAnalysisConfig {
  modality: 'image' | 'video' | 'audio';
  title: string;
  subtitle: string;
  accept: string;
  formatsLabel: string;
  maxMb: number;
  note: string;
}

const CONFIGS: Record<'image' | 'video' | 'audio', MediaAnalysisConfig> = {
  image: {
    modality: 'image',
    title: 'Image Verification',
    subtitle: 'Safe metadata inspection, Tesseract OCR, optional vision observations, and caption consistency checks.',
    accept: '.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp',
    formatsLabel: 'JPG, JPEG, PNG, WEBP',
    maxMb: 10,
    note: 'Metadata can be missing or altered and never proves authenticity on its own. Synthetic-media detectors run only if configured.',
  },
  video: {
    modality: 'video',
    title: 'Video Verification',
    subtitle: 'Asynchronous OpenCV keyframe extraction, optional speech transcription, and claim verification.',
    accept: '.mp4,.mov,.webm,video/mp4,video/quicktime,video/webm',
    formatsLabel: 'MP4, MOV, WEBM',
    maxMb: 80,
    note: 'Videos are processed asynchronously. Editing or deepfake manipulation is never claimed unless a configured detector actually ran.',
  },
  audio: {
    modality: 'audio',
    title: 'Audio Verification',
    subtitle: 'Whisper-compatible speech-to-text transcription and factual claim verification.',
    accept: '.mp3,.wav,.m4a,.aac,audio/mpeg,audio/wav,audio/mp4,audio/aac',
    formatsLabel: 'MP3, WAV, M4A, AAC',
    maxMb: 25,
    note: 'TRUTHGUARD AI never identifies real people from voice and does not claim speaker authenticity.',
  },
};

export const MediaAnalysisPage: React.FC<{ modality: 'image' | 'video' | 'audio' }> = ({ modality }) => {
  const cfg = CONFIGS[modality];
  const navigate = useNavigate();
  const { showToast } = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState('');
  const [language, setLanguage] = useState<LanguageOption>('auto');
  const [context, setContext] = useState('');
  const [sourceUrl, setSourceUrl] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [jobStatus, setJobStatus] = useState<AnalysisStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const Icon = modality === 'image' ? Image : modality === 'video' ? Video : Mic;

  // Poll backend status for async video/audio jobs
  useEffect(() => {
    if (!jobStatus || ['COMPLETED', 'PARTIAL', 'FAILED'].includes(jobStatus.status)) return;
    const timer = window.setInterval(async () => {
      try {
        const next = await analysisApi.getStatus(jobStatus.id);
        setJobStatus(next);
        if (['COMPLETED', 'PARTIAL'].includes(next.status)) {
          showToast('Media verification finished.', 'success');
          navigate(`/results/${next.id}`);
        } else if (next.status === 'FAILED') {
          setError(next.error_message || 'Background media analysis failed.');
        }
      } catch {
        // Keep polling transiently
      }
    }, 1500);
    return () => window.clearInterval(timer);
  }, [jobStatus, navigate, showToast]);

  const handleFileSelect = (selected: File | null) => {
    setError(null);
    if (!selected) return;
    if (selected.size > cfg.maxMb * 1024 * 1024) {
      setError(`File exceeds the ${cfg.maxMb} MB limit.`);
      return;
    }
    setFile(selected);
  };

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a file to upload.');
      return;
    }
    setError(null);
    setSubmitting(true);
    setUploadProgress(0);

    const fd = new FormData();
    fd.append('file', file);
    if (title.trim()) fd.append('title', title.trim());
    fd.append('language', language);
    if (context.trim()) fd.append('context', context.trim());
    if (sourceUrl.trim()) fd.append('source_url', sourceUrl.trim());

    try {
      const res = await analysisApi.uploadMedia(modality, fd, setUploadProgress);
      if ('claims' in res || ['COMPLETED', 'PARTIAL'].includes(res.status)) {
        showToast('Analysis complete.', 'success');
        navigate(`/results/${res.id}`);
      } else {
        setJobStatus(res as AnalysisStatusResponse);
        showToast('File uploaded. Processing asynchronously...', 'info');
      }
    } catch (err) {
      const msg = extractErrorMessage(err, 'Upload or analysis failed.');
      setError(msg);
      showToast(msg, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-start gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-cyan/30 bg-cyan/10 text-cyan">
          <Icon className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-ink">{cfg.title}</h2>
          <p className="text-sm text-muted">{cfg.subtitle}</p>
        </div>
      </div>

      <Card>
        <form onSubmit={onSubmit} className="space-y-5">
          {error && (
            <div role="alert" className="rounded-xl border border-[#FF5D6C]/40 bg-[#FF5D6C]/10 p-3 text-xs text-[#FF5D6C]">
              {error}
            </div>
          )}

          {/* Drag-and-drop uploader */}
          <motion.div
            animate={dragOver ? { scale: 1.01 } : { scale: 1 }}
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              handleFileSelect(e.dataTransfer.files?.[0] || null);
            }}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click();
            }}
            className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition ${
              dragOver
                ? 'border-neon bg-neon/10'
                : 'border-charcoal bg-void/50 hover:border-cyan/50 hover:bg-elevated/40'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept={cfg.accept}
              className="hidden"
              onChange={(e) => handleFileSelect(e.target.files?.[0] || null)}
            />
            <UploadCloud className="mx-auto h-10 w-10 text-cyan" />
            <p className="mt-3 text-sm font-medium text-ink">
              {file ? file.name : `Drop a ${modality} file here, or click to browse`}
            </p>
            <p className="mt-1 font-mono text-xs text-muted">
              Supported: {cfg.formatsLabel} · Max {cfg.maxMb} MB
            </p>
            {file && (
              <p className="mt-2 font-mono text-[11px] text-neon">
                {(file.size / (1024 * 1024)).toFixed(2)} MB selected
              </p>
            )}
          </motion.div>

          {(submitting || jobStatus) && (
            <div className="space-y-2 rounded-xl border border-charcoal bg-elevated p-4">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2 text-ink">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-neon" />
                  {jobStatus ? jobStatus.current_stage : 'Uploading file securely...'}
                </span>
                <span className="font-mono text-cyan">
                  {jobStatus ? `${jobStatus.progress_percent}%` : `${uploadProgress}%`}
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-void">
                <motion.div
                  className="h-full bg-gradient-to-r from-cyan to-neon"
                  animate={{ width: `${jobStatus ? jobStatus.progress_percent : uploadProgress}%` }}
                  transition={{ duration: 0.25 }}
                />
              </div>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="media-title" className="mb-1.5 block text-xs font-medium text-muted">Title (optional)</label>
              <input
                id="media-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder={`e.g., Submitted ${modality} claim`}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="media-lang" className="mb-1.5 block text-xs font-medium text-muted">Language</label>
              <select
                id="media-lang"
                value={language}
                onChange={(e) => setLanguage(e.target.value as LanguageOption)}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              >
                <option value="auto">Auto-detect</option>
                <option value="en">English</option>
                <option value="te">Telugu (తెలుగు)</option>
                <option value="hi">Hindi (हिन्दी)</option>
              </select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="media-context" className="mb-1.5 block text-xs font-medium text-muted">Caption / Context to compare (optional)</label>
              <input
                id="media-context"
                type="text"
                value={context}
                onChange={(e) => setContext(e.target.value)}
                placeholder="Paste any accompanying caption or claim..."
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="media-url" className="mb-1.5 block text-xs font-medium text-muted">Source URL (optional)</label>
              <input
                id="media-url"
                type="url"
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
                placeholder="https://..."
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2.5 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>
          </div>

          <p className="rounded-xl border border-charcoal bg-void/60 px-3.5 py-2.5 text-xs text-muted">
            Consent & safety notice: Only upload media you are authorized to analyze. {cfg.note}
          </p>

          <div className="flex justify-end">
            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={submitting || Boolean(jobStatus && !['COMPLETED', 'PARTIAL', 'FAILED'].includes(jobStatus.status))}
              disabled={!file}
            >
              Upload & Analyze
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};
