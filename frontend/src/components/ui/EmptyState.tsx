import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldQuestion } from 'lucide-react';
import { Button } from './Button';

interface EmptyStateProps {
  title: string;
  description: string;
  ctaLabel?: string;
  ctaTo?: string;
  icon?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  ctaLabel,
  ctaTo,
  icon,
}) => (
  <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-charcoal bg-surface/60 px-6 py-12 text-center">
    <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl border border-charcoal bg-elevated text-cyan">
      {icon || <ShieldQuestion className="h-6 w-6" />}
    </div>
    <h3 className="text-base font-semibold text-ink">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-muted">{description}</p>
    {ctaLabel && ctaTo && (
      <Link to={ctaTo} className="mt-5">
        <Button variant="primary" size="sm">
          {ctaLabel}
        </Button>
      </Link>
    )}
  </div>
);
