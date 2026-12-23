import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  GitCompareArrows,
  HelpCircle,
  MinusCircle,
  XCircle,
} from 'lucide-react';
import { clsx } from 'clsx';
import type { EvidenceStrength, ServiceStatus, Verdict } from '@/types/api';

const VERDICT_CONFIG: Record<Verdict, { label: string; className: string; icon: React.ReactNode }> = {
  VERIFIED: {
    label: 'VERIFIED',
    className: 'border-neon/40 bg-neon/10 text-neon',
    icon: <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  MISLEADING: {
    label: 'MISLEADING',
    className: 'border-[#FF5D6C]/40 bg-[#FF5D6C]/10 text-[#FF5D6C]',
    icon: <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  UNVERIFIED: {
    label: 'UNVERIFIED',
    className: 'border-[#F5B841]/40 bg-[#F5B841]/10 text-[#F5B841]',
    icon: <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />,
  },
  MIXED: {
    label: 'MIXED',
    className: 'border-cyan/40 bg-cyan/10 text-cyan',
    icon: <GitCompareArrows className="h-3.5 w-3.5" aria-hidden="true" />,
  },
};

export const VerdictBadge: React.FC<{ verdict?: Verdict | null; size?: 'sm' | 'lg' }> = ({
  verdict,
  size = 'sm',
}) => {
  const key: Verdict = verdict || 'UNVERIFIED';
  const cfg = VERDICT_CONFIG[key];
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1.5 rounded-full border font-mono font-medium tracking-wide',
        size === 'lg' ? 'px-3.5 py-1.5 text-sm' : 'px-2.5 py-0.5 text-[11px]',
        cfg.className
      )}
    >
      {cfg.icon}
      <span>{cfg.label}</span>
    </span>
  );
};

export const EvidenceStrengthBadge: React.FC<{ strength: EvidenceStrength }> = ({ strength }) => {
  const colorMap: Record<EvidenceStrength, string> = {
    STRONG: 'border-neon/30 text-neon bg-neon/5',
    MODERATE: 'border-cyan/30 text-cyan bg-cyan/5',
    LIMITED: 'border-[#F5B841]/30 text-[#F5B841] bg-[#F5B841]/5',
    INSUFFICIENT: 'border-charcoal text-muted bg-elevated',
  };
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-[11px] font-medium',
        colorMap[strength]
      )}
    >
      {strength}
    </span>
  );
};

export const ServiceStatusBadge: React.FC<{ status: ServiceStatus }> = ({ status }) => {
  const map: Record<ServiceStatus, { className: string; icon: React.ReactNode }> = {
    COMPLETED: { className: 'text-neon border-neon/30 bg-neon/10', icon: <CheckCircle2 className="h-3 w-3" /> },
    UNAVAILABLE: { className: 'text-[#F5B841] border-[#F5B841]/30 bg-[#F5B841]/10', icon: <MinusCircle className="h-3 w-3" /> },
    FAILED: { className: 'text-[#FF5D6C] border-[#FF5D6C]/30 bg-[#FF5D6C]/10', icon: <XCircle className="h-3 w-3" /> },
    SKIPPED: { className: 'text-muted border-charcoal bg-elevated', icon: <MinusCircle className="h-3 w-3" /> },
  };
  const cfg = map[status];
  return (
    <span className={clsx('inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px]', cfg.className)}>
      {cfg.icon}
      {status}
    </span>
  );
};
