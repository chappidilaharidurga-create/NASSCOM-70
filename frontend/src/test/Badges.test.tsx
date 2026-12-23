import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { EvidenceStrengthBadge, VerdictBadge } from '@/components/ui/Badges';

describe('Verdict and Evidence badges', () => {
  it('renders all four verdicts with text labels', () => {
    render(
      <div>
        <VerdictBadge verdict="VERIFIED" />
        <VerdictBadge verdict="MISLEADING" />
        <VerdictBadge verdict="UNVERIFIED" />
        <VerdictBadge verdict="MIXED" />
      </div>
    );
    expect(screen.getByText('VERIFIED')).toBeInTheDocument();
    expect(screen.getByText('MISLEADING')).toBeInTheDocument();
    expect(screen.getByText('UNVERIFIED')).toBeInTheDocument();
    expect(screen.getByText('MIXED')).toBeInTheDocument();
  });

  it('defaults null verdict to UNVERIFIED', () => {
    render(<VerdictBadge verdict={null} />);
    expect(screen.getByText('UNVERIFIED')).toBeInTheDocument();
  });

  it('renders evidence strength badge separately from verdict', () => {
    render(<EvidenceStrengthBadge strength="INSUFFICIENT" />);
    expect(screen.getByText('INSUFFICIENT')).toBeInTheDocument();
  });
});
