import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  MessageSquare,
  Scale,
  ShieldAlert,
  Smile,
  XCircle,
} from 'lucide-react';

export const VERDICT_STYLES = {
  SUPPORTED: {
    label: 'Supported',
    color: '#6ee7b7',
    bg: 'rgba(16, 185, 129, 0.15)',
    border: 'rgba(16, 185, 129, 0.42)',
    Icon: CheckCircle2,
  },
  CONTRADICTED: {
    label: 'Contradicted',
    color: '#fca5a5',
    bg: 'rgba(239, 68, 68, 0.16)',
    border: 'rgba(239, 68, 68, 0.44)',
    Icon: XCircle,
  },
  MISLEADING_CONTEXT: {
    label: 'Misleading Context',
    color: '#fcd34d',
    bg: 'rgba(245, 158, 11, 0.16)',
    border: 'rgba(245, 158, 11, 0.44)',
    Icon: AlertTriangle,
  },
  PARTIALLY_SUPPORTED: {
    label: 'Partially Supported',
    color: '#a5b4fc',
    bg: 'rgba(99, 102, 241, 0.18)',
    border: 'rgba(99, 102, 241, 0.45)',
    Icon: Scale,
  },
  OUTDATED_INFORMATION: {
    label: 'Outdated Information',
    color: '#7dd3fc',
    bg: 'rgba(14, 165, 233, 0.16)',
    border: 'rgba(14, 165, 233, 0.44)',
    Icon: Clock,
  },
  OPINION_OR_NON_FACTUAL: {
    label: 'Opinion / Non-Factual',
    color: '#cbd5e1',
    bg: 'rgba(148, 163, 184, 0.15)',
    border: 'rgba(148, 163, 184, 0.36)',
    Icon: MessageSquare,
  },
  SATIRE_OR_PARODY: {
    label: 'Satire or Parody',
    color: '#d8b4fe',
    bg: 'rgba(139, 92, 246, 0.18)',
    border: 'rgba(139, 92, 246, 0.45)',
    Icon: Smile,
  },
  UNVERIFIABLE: {
    label: 'Unverifiable',
    color: '#d6d3d1',
    bg: 'rgba(168, 162, 158, 0.14)',
    border: 'rgba(168, 162, 158, 0.36)',
    Icon: HelpCircle,
  },
  INSUFFICIENT_EVIDENCE: {
    label: 'Insufficient Evidence',
    color: '#cbd5e1',
    bg: 'rgba(100, 116, 139, 0.16)',
    border: 'rgba(148, 163, 184, 0.45)',
    dashed: true,
    Icon: ShieldAlert,
  },
};

export default function VerdictBadge({ verdict, size = 'md', showKannada = false, verdictKn = '' }) {
  const key = (verdict || 'INSUFFICIENT_EVIDENCE').toUpperCase();
  const style = VERDICT_STYLES[key] || VERDICT_STYLES.INSUFFICIENT_EVIDENCE;
  const { Icon } = style;
  const isLarge = size === 'lg';

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: isLarge ? '0.5rem' : '0.35rem',
        padding: isLarge ? '0.42rem 0.9rem' : '0.24rem 0.62rem',
        borderRadius: '999px',
        fontSize: isLarge ? '0.92rem' : '0.78rem',
        fontWeight: 700,
        color: style.color,
        backgroundColor: style.bg,
        border: `1px ${style.dashed ? 'dashed' : 'solid'} ${style.border}`,
        lineHeight: 1.25,
      }}
    >
      <Icon size={isLarge ? 17 : 13} aria-hidden="true" />
      <span>{style.label}</span>
      {showKannada && verdictKn ? (
        <span style={{ fontWeight: 500, opacity: 0.9 }}>· {verdictKn.split('(')[0].trim()}</span>
      ) : null}
    </span>
  );
}
