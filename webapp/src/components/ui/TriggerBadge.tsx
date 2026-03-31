import React from 'react';
import { AlertTriangle, Mic, type LucideIcon } from 'lucide-react';

import type { Trigger } from '../../types/videoTypes';


// ── Trigger metadata ──────────────────────────────────────────────────────────

/** Visual metadata for a recording trigger type. */
export interface TriggerMeta {
  icon: LucideIcon;
  label: string;
  color: string;
}

/**
 * Full-length labels used in tables and detail views.
 * Single source of truth — previously duplicated across 4 pages.
 */
export const TRIGGER_META: Record<Trigger, TriggerMeta> = {
  crash: { icon: AlertTriangle, label: 'CRASH DETECTED', color: 'var(--red)' },
  voice: { icon: Mic,           label: 'VOICE TRIGGER',  color: 'var(--yellow)' },
};

/**
 * Short labels used in grid cards where horizontal space is limited.
 */
export const TRIGGER_META_SHORT: Record<Trigger, TriggerMeta> = {
  crash: { icon: AlertTriangle, label: 'CRASH', color: 'var(--red)' },
  voice: { icon: Mic,           label: 'VOICE', color: 'var(--yellow)' },
};


// ── Component ─────────────────────────────────────────────────────────────────

interface TriggerBadgeProps {
  trigger: Trigger;
  /**
   * When true, uses the short label variant ("CRASH" instead of "CRASH DETECTED").
   * Intended for compact grid cards. Defaults to false.
   */
  short?: boolean;
  className?: string;
}

/**
 * Coloured pill badge showing the trigger type of a recording.
 * Styling is applied via inline CSS custom properties so the component
 * stays portable without requiring a separate CSS module.
 */
export function TriggerBadge({ trigger, short = false, className }: TriggerBadgeProps) {
  const meta = short ? TRIGGER_META_SHORT[trigger] : TRIGGER_META[trigger];
  const { icon: Icon, label, color } = meta;

  return (
    <span
      className={className}
      style={{
        '--c': color,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        fontFamily: 'var(--font-mono)',
        fontSize: '10px',
        letterSpacing: '0.1em',
        color: 'var(--c)',
        background: 'color-mix(in srgb, var(--c) 10%, transparent)',
        border: '1px solid color-mix(in srgb, var(--c) 30%, transparent)',
        padding: '3px 8px',
        whiteSpace: 'nowrap',
      } as React.CSSProperties}
    >
      <Icon size={10} />
      {label}
    </span>
  );
}
