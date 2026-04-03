import React from 'react';

import { TRIGGER_META, TRIGGER_META_SHORT } from './triggerMeta';
import type { Trigger } from '../../types/videoTypes';
import styles from './TriggerBadge.module.css';


// ── Types ─────────────────────────────────────────────────────────────────────

interface TriggerBadgeProps {
  trigger: Trigger;
  /**
   * When true, uses the short label variant ("CRASH" instead of "CRASH DETECTED").
   * Intended for compact grid cards where horizontal space is limited.
   * Defaults to false.
   */
  short?: boolean;
  /** Optional extra class merged onto the root element. */
  className?: string;
}


// ── Component ─────────────────────────────────────────────────────────────────

/**
 * Coloured pill badge that shows the trigger type of a recording.
 *
 * The colour is driven by the --c CSS custom property set inline per instance,
 * which keeps the component stateless and portable.
 *
 * Metadata (icons, labels, colours) is imported from triggerMeta.ts rather than
 * defined here, so this file only exports a component and satisfies the
 * react-refresh/only-export-components ESLint rule.
 */
export function TriggerBadge({ trigger, short = false, className }: TriggerBadgeProps) {
  const meta = short ? TRIGGER_META_SHORT[trigger] : TRIGGER_META[trigger];
  const { icon: Icon, label, color } = meta;

  return (
    <span
      className={`${styles.badge} ${className ?? ''}`}
      style={{ '--c': color } as React.CSSProperties}
    >
      <Icon size={10} />
      {label}
    </span>
  );
}
