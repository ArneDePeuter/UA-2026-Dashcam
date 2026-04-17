import { useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';

import { videoPath } from '../../lib/api';
import { TriggerBadge } from './TriggerBadge';
import type { CrashDetail } from '../../types/videoTypes';
import styles from './RecordingsTable.module.css';


// ── Types ─────────────────────────────────────────────────────────────────────

interface RecordingsTableProps {
  /** Full list of crash events to render (pre-filtered by the caller if needed). */
  videos: CrashDetail[];
  /**
   * Maximum number of rows to show. When omitted all rows are rendered.
   * Used by Dashboard and DeviceDashboard to cap at a recent-items preview.
   */
  limit?: number;
  /**
   * True total count (may differ from videos.length when a limit is applied).
   * Required for the "view all N recordings" footer button to appear.
   */
  total?: number;
  /**
   * Callback invoked when the user clicks "view all".
   * The button only renders when onViewAll is provided AND total > limit.
   */
  onViewAll?: () => void;
}


// ── Component ─────────────────────────────────────────────────────────────────

/**
 * Shared recordings table used by Dashboard and DeviceDashboard.
 * Clicking a row navigates to the VideoDetail page for that recording.
 *
 * Previously duplicated in both pages — now a single source of truth.
 */
export function RecordingsTable({ videos, limit, total, onViewAll }: RecordingsTableProps) {
  const navigate = useNavigate();

  const rows = limit ? videos.slice(0, limit) : videos;
  const showViewAll = onViewAll !== undefined
    && total !== undefined
    && total > (limit ?? 0);

  return (
    <>
      <table className={styles.table}>
        <thead>
        <tr>
          <th>REASON</th>
          <th>DATE / TIME</th>
          <th>NAME / EVENT</th>
          <th>VIDEO</th>
          <th />
        </tr>
        </thead>

        <tbody>
        {rows.map((v) => (
          <tr
            key={`${v.device_id}/${v.event_id}`}
            className={styles.row}
            onClick={() => navigate(videoPath(v.device_id, v.event_id))}
          >
            <td>
              <TriggerBadge reason={v.reason} />
            </td>

            <td className={styles.mono}>
              {new Date(v.timestamp_ms).toLocaleString()}
            </td>

            <td className={`${styles.mono} ${styles.filename}`}>
              {v.name ?? v.event_id}
            </td>

            <td className={styles.mono}>
              {v.video
                ? <span style={{ color: 'var(--green)' }}>YES</span>
                : <span className={styles.faint}>—</span>
              }
            </td>

            <td>
              <button className={styles.viewBtn}>
                <span>VIEW</span>
                <ArrowRight size={10} />
              </button>
            </td>
          </tr>
        ))}
        </tbody>
      </table>

      {showViewAll && (
        <button className={styles.allBtn} onClick={onViewAll}>
          <span>VIEW ALL {total} RECORDINGS</span>
          <ArrowRight size={16} />
        </button>
      )}
    </>
  );
}
