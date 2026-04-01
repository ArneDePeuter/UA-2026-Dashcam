import { useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';

import { TriggerBadge } from './TriggerBadge';
import type { Video } from '../../types/videoTypes';
import styles from './RecordingsTable.module.css';


// ── Types ─────────────────────────────────────────────────────────────────────

interface RecordingsTableProps {
  /** Full list of videos to render (pre-filtered by the caller if needed). */
  videos: Video[];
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
            <th>TRIGGER</th>
            <th>DATE / TIME</th>
            <th>SPEED</th>
            <th>FILE</th>
            <th />
          </tr>
        </thead>

        <tbody>
          {rows.map((v) => (
            <tr
              key={v.video_id}
              className={styles.row}
              onClick={() => navigate(`/videos/${v.video_id}`)}
            >
              <td>
                <TriggerBadge trigger={v.trigger} />
              </td>

              <td className={styles.mono}>
                {new Date(v.recorded_at).toLocaleString()}
              </td>

              <td className={styles.mono}>
                {v.speed_kmh != null
                  ? `${Math.round(v.speed_kmh)} km/h`
                  : <span className={styles.faint}>—</span>
                }
              </td>

              <td className={`${styles.mono} ${styles.filename}`}>
                {v.filename}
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
