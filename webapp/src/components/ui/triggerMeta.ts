import { AlertTriangle, Mic, type LucideIcon } from 'lucide-react';

import type { Trigger } from '../../types/videoTypes';


// ── Types ─────────────────────────────────────────────────────────────────────

/** Visual metadata associated with a recording trigger type. */
export interface TriggerMeta {
  icon: LucideIcon;
  label: string;
  /** CSS colour value, e.g. "var(--red)". Used as a CSS custom property. */
  color: string;
}


// ── Constants ─────────────────────────────────────────────────────────────────

/**
 * Full-length trigger labels used in tables and detail views.
 * Single source of truth — previously duplicated across 4 page components.
 *
 * Kept in a separate file from TriggerBadge.tsx so non-component imports
 * don't trigger the react-refresh/only-export-components ESLint warning.
 */
export const TRIGGER_META: Record<Trigger, TriggerMeta> = {
  crash: { icon: AlertTriangle, label: 'CRASH DETECTED', color: 'var(--red)' },
  voice: { icon: Mic,           label: 'VOICE TRIGGER',  color: 'var(--yellow)' },
};

/**
 * Short trigger labels used in the video grid cards where space is limited.
 * ("CRASH" instead of "CRASH DETECTED", "VOICE" instead of "VOICE TRIGGER")
 */
export const TRIGGER_META_SHORT: Record<Trigger, TriggerMeta> = {
  crash: { icon: AlertTriangle, label: 'CRASH', color: 'var(--red)' },
  voice: { icon: Mic,           label: 'VOICE', color: 'var(--yellow)' },
};
