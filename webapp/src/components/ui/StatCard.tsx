import styles from './StatCard.module.css';


// ── Types ─────────────────────────────────────────────────────────────────────

interface StatCardProps {
  /** Short all-caps label rendered below the value. */
  label: string;
  /** The primary number or string to display prominently. */
  value: string | number;
  /** Optional secondary line below the label. */
  sub?: string;
  /** Optional CSS colour override for the value (e.g. "var(--red)"). */
  valueColor?: string;
}


// ── Component ─────────────────────────────────────────────────────────────────

/**
 * Metric card used on Dashboard and DeviceDashboard.
 * Displays a large value with a small label underneath.
 * The left accent bar colour is controlled by --accent in the CSS module.
 *
 * Previously defined inline inside Dashboard.tsx and mirrored in
 * DeviceDashboard.tsx; now a shared component to keep them in sync.
 */
export function StatCard({ label, value, sub, valueColor }: StatCardProps) {
  return (
    <div className={styles.card}>
      <div
        className={styles.value}
        style={valueColor ? { color: valueColor } : undefined}
      >
        {value}
      </div>

      <div className={styles.label}>
        {label}
      </div>

      {sub && (
        <div className={styles.sub}>
          {sub}
        </div>
      )}
    </div>
  );
}
