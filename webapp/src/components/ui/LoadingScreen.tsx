import React from 'react';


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
    <div
      style={{
        fontFamily: 'var(--font-mono)',
        fontSize: '12px',
        color: 'var(--text-faint)',
        letterSpacing: '0.2em',
        padding: '60px',
        textAlign: 'center',
      }}
    >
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
    <div
      style={{
        textAlign: 'center',
        padding: '80px 20px',
        fontFamily: 'var(--font-display)',
        fontSize: '14px',
        letterSpacing: '0.15em',
        color: 'var(--text-faint)',
      }}
    >
      {icon && (
        <div style={{ marginBottom: '16px', opacity: 0.3 }}>
          {icon}
        </div>
      )}

      <div>{title}</div>

      {sub && (
        <div
          style={{
            fontFamily: 'var(--font-body)',
            fontSize: '13px',
            color: 'var(--text-faint)',
            marginTop: '6px',
            letterSpacing: 0,
          }}
        >
          {sub}
        </div>
      )}

      {action && (
        <div style={{ marginTop: '16px' }}>
          {action}
        </div>
      )}
    </div>
  );
}
