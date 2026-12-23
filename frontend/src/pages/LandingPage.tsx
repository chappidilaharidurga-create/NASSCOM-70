import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  FileSearch,
  FileText,
  Image,
  Lock,
  Mic,
  Scale,
  ShieldCheck,
  Video,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

const MODALITIES = [
  {
    icon: FileText,
    title: 'Text Verification',
    desc: 'Extract atomic factual claims from articles, posts, and messages, then evaluate them strictly against retrieved sources.',
  },
  {
    icon: Image,
    title: 'Image Inspection',
    desc: 'Safe metadata parsing, OCR extraction, optional vision observations, and caption consistency checks with transparent limits.',
  },
  {
    icon: Video,
    title: 'Video Analysis',
    desc: 'Asynchronous keyframe sampling, speech transcription where configured, and timestamped claim verification.',
  },
  {
    icon: Mic,
    title: 'Audio Verification',
    desc: 'Whisper-compatible speech-to-text transcription and factual claim checking—without ever claiming speaker identity.',
  },
];

const WORKFLOW_STEPS = [
  { step: '01', title: 'Validate & Extract', desc: 'Securely validate input signatures and extract text, OCR, transcripts, and atomic claims.' },
  { step: '02', title: 'Retrieve Evidence', desc: 'Query configured search and fact-check providers, prioritizing primary and official sources.' },
  { step: '03', title: 'Evaluate Transparently', desc: 'Separate verdict, evidence strength, source credibility factors, and model confidence.' },
  { step: '04', title: 'Audit & Report', desc: 'Persist full service availability logs and export a factual PDF investigation report.' },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="relative min-h-screen overflow-hidden bg-void text-ink">
      {/* Subtle animated background */}
      <div className="pointer-events-none fixed inset-0 cyber-grid opacity-70" />
      <motion.div
        animate={{ opacity: [0.18, 0.3, 0.18], scale: [1, 1.06, 1] }}
        transition={{ duration: 10, repeat: Infinity, ease: 'easeInOut' }}
        className="pointer-events-none fixed -top-40 left-1/2 h-[420px] w-[720px] -translate-x-1/2 rounded-full bg-neon/10 blur-[120px]"
      />

      {/* Header */}
      <header className="relative z-10 border-b border-charcoal/80 bg-void/70 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-neon/40 bg-neon/10 text-neon">
              <ShieldCheck className="h-5 w-5" />
            </span>
            <span className="text-sm font-bold tracking-wider">TRUTHGUARD AI</span>
          </Link>
          <div className="flex items-center gap-3">
            <Link to="/login">
              <Button variant="ghost" size="sm">Sign In</Button>
            </Link>
            <Link to="/register">
              <Button variant="primary" size="sm">Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative z-10 mx-auto max-w-6xl px-6 pb-20 pt-24 text-center">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="mb-6 inline-flex items-center gap-2 rounded-full border border-charcoal bg-surface px-4 py-1.5 font-mono text-xs text-cyan"
        >
          <Scale className="h-3.5 w-3.5" />
          Evidence-Based Multimodal Fact Verification
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.08 }}
          className="mx-auto max-w-4xl text-4xl font-bold tracking-tight text-ink sm:text-6xl"
        >
          Question the Content.{' '}
          <span className="text-neon">Verify the Truth.</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.16 }}
          className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-muted sm:text-lg"
        >
          TRUTHGUARD AI investigates potentially misleading text, images, videos, and audio.
          It extracts verifiable claims, compares them against real retrieved evidence, discloses
          every service limitation, and generates explainable audit reports.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, delay: 0.24 }}
          className="mt-9 flex flex-wrap items-center justify-center gap-4"
        >
          <Link to="/register">
            <Button variant="primary" size="lg" icon={<ArrowRight className="h-4 w-4" />}>
              Get Started
            </Button>
          </Link>
          <a href="#features">
            <Button variant="secondary" size="lg">Explore Features</Button>
          </a>
        </motion.div>
      </section>

      {/* Modalities */}
      <section id="features" className="relative z-10 mx-auto max-w-6xl px-6 py-16">
        <div className="mb-10">
          <p className="font-mono text-xs uppercase tracking-widest text-neon">Four Modalities</p>
          <h2 className="mt-2 text-2xl font-bold sm:text-3xl">Unified investigation across media</h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {MODALITIES.map((m, idx) => {
            const Icon = m.icon;
            return (
              <motion.div
                key={m.title}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.35, delay: idx * 0.06 }}
              >
                <Card hoverable className="h-full">
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl border border-charcoal bg-elevated text-cyan">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-ink">{m.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{m.desc}</p>
                </Card>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* Workflow */}
      <section className="relative z-10 mx-auto max-w-6xl px-6 py-16">
        <div className="mb-10">
          <p className="font-mono text-xs uppercase tracking-widest text-cyan">Explainable Pipeline</p>
          <h2 className="mt-2 text-2xl font-bold sm:text-3xl">Four verdicts. Zero invented citations.</h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {WORKFLOW_STEPS.map((w) => (
            <Card key={w.step} className="relative">
              <div className="font-mono text-xs text-neon">{w.step}</div>
              <h3 className="mt-2 text-base font-semibold text-ink">{w.title}</h3>
              <p className="mt-2 text-sm text-muted">{w.desc}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* Privacy & Security */}
      <section className="relative z-10 mx-auto max-w-6xl px-6 py-16">
        <Card className="border-charcoal/90 bg-gradient-to-br from-surface via-surface to-elevated p-8">
          <div className="grid gap-8 md:grid-cols-2 md:items-center">
            <div>
              <div className="mb-3 inline-flex items-center gap-2 font-mono text-xs text-neon">
                <Lock className="h-4 w-4" />
                Privacy & Security by Design
              </div>
              <h2 className="text-2xl font-bold">Built for honest, auditable verification</h2>
              <p className="mt-3 text-sm leading-relaxed text-muted">
                Uploads are validated by file signature, stored outside the public web root with
                randomized keys, and deleted alongside their records. External fetches enforce
                SSRF protection, and missing AI providers explicitly report UNAVAILABLE rather than
                fabricating scores or citations.
              </p>
            </div>
            <div className="grid gap-3 font-mono text-xs text-muted">
              <div className="flex items-center gap-3 rounded-xl border border-charcoal bg-void/60 p-3">
                <FileSearch className="h-4 w-4 text-cyan" />
                <span>Verdicts: VERIFIED · MISLEADING · UNVERIFIED · MIXED</span>
              </div>
              <div className="flex items-center gap-3 rounded-xl border border-charcoal bg-void/60 p-3">
                <ShieldCheck className="h-4 w-4 text-neon" />
                <span>Argon2 password hashing & HttpOnly JWT cookies</span>
              </div>
              <div className="flex items-center gap-3 rounded-xl border border-charcoal bg-void/60 p-3">
                <Scale className="h-4 w-4 text-[#F5B841]" />
                <span>Separates confidence, evidence strength & credibility</span>
              </div>
            </div>
          </div>
        </Card>
      </section>

      <footer className="relative z-10 border-t border-charcoal py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-6 text-xs text-muted sm:flex-row">
          <span>TRUTHGUARD AI — v1.0.0</span>
          <span>Automated verification assists investigation and does not replace human review.</span>
        </div>
      </footer>
    </div>
  );
};
