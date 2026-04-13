import { AlertTriangle, Mic, type LucideIcon } from 'lucide-react';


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
 * Full-length trigger labels for the two known reason values.
 * Kept in a separate file from TriggerBadge.tsx so non-component imports
 * don't trigger the react-refresh/only-export-components ESLint warning.
 */
const KNOWN_REASONS: Record<string, TriggerMeta> = {
  crash: { icon: AlertTriangle, label: 'CRASH DETECTED', color: 'var(--red)'    },
  voice: { icon: Mic,           label: 'VOICE TRIGGER',  color: 'var(--yellow)' },
};


// ── Helpers ───────────────────────────────────────────────────────────────────

/**
 * Returns display metadata for a backend reason string.
 * Recognises the known values "crash" and "voice" with their original icons
 * and colours. Any other reason falls back to the crash icon in red.
 */
export function getReasonMeta(reason: string): TriggerMeta {
  return KNOWN_REASONS[reason.toLowerCase()] ?? {
    icon:  AlertTriangle,
    label: reason.toUpperCase(),
    color: 'var(--red)',
  };
}
