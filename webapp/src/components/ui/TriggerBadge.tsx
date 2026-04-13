import React from 'react';

import { getReasonMeta } from './triggerMeta';
import styles from './TriggerBadge.module.css';


// ── Types ─────────────────────────────────────────────────────────────────────

interface TriggerBadgeProps {
  /** Reason string from the backend — "crash" and "voice" get their original
   *  icons and colours; any other value falls back to the crash icon in red. */
  reason: string;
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
export function TriggerBadge({ reason, className }: TriggerBadgeProps) {
  const { icon: Icon, label, color } = getReasonMeta(reason);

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
