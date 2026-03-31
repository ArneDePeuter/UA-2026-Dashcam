import React from 'react';

import styles from './LoadingScreen.module.css';


// ── LoadingScreen ─────────────────────────────────────────────────────────────

interface LoadingScreenProps {
  /** Text to display. Defaults to "LOADING…". Also used for error messages. */
  message?: string;
}

/**
 * Full-page centred status screen used for both loading and error states.
 * Replaces the repeated inline loading divs that were in every page component.
 */
export function LoadingScreen({ message = 'LOADING…' }: LoadingScreenProps) {
  return (
    <div className={styles.loading}>
      {message}
    </div>
  );
}


// ── EmptyState ────────────────────────────────────────────────────────────────

interface EmptyStateProps {
  /** Optional icon shown above the title (e.g. a large symbol or Lucide icon). */
  icon?: React.ReactNode;
  /** Primary message, rendered in display font with letter-spacing. */
  title: string;
  /** Secondary explanation shown below the title in smaller body font. */
  sub?: string;
  /** Optional action element (e.g. a button) rendered below the sub text. */
  action?: React.ReactNode;
}

/**
 * Centred empty-state block for pages or sections that have no data to show.
 * Accepts an optional icon, title, sub-text, and action slot.
 */
export function EmptyState({ icon, title, sub, action }: EmptyStateProps) {
  return (
    <div className={styles.empty}>
      {icon && (
        <div className={styles.emptyIcon}>
          {icon}
        </div>
      )}

      <div>{title}</div>

      {sub && (
        <div className={styles.emptySub}>
          {sub}
        </div>
      )}

      {action && (
        <div className={styles.emptyAction}>
          {action}
        </div>
      )}
    </div>
  );
}
