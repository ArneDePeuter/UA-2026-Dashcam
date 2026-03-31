import React, { useState, type MouseEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { Trash2, Play } from 'lucide-react';

import { fetchVideos, deleteVideo } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { TRIGGER_META } from '../components/ui/TriggerBadge';
import { LoadingScreen, EmptyState } from '../components/ui/LoadingScreen';
import type { Video, Trigger } from '../types/videoTypes';
import styles from './Videos.module.css';


// ── Types ─────────────────────────────────────────────────────────────────────

type FilterValue = 'all' | Trigger;


// ── Constants ─────────────────────────────────────────────────────────────────

/** All available filter options shown as toggle buttons above the grid. */
const FILTERS: FilterValue[] = ['all', 'crash', 'voice'];

/** Maximum number of videos fetched in a single request. */
const FETCH_LIMIT = 200;


// ── Helpers ───────────────────────────────────────────────────────────────────

/**
 * Formats a duration in seconds as "M:SS".
 * @example formatDuration(90) → "1:30"
 */
function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const secs    = String(Math.round(seconds % 60)).padStart(2, '0');
  return `${minutes}:${secs}`;
}


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Videos page — shows all recordings as a grid of cards.
 * Supports client-side filtering by trigger type (all / crash / voice).
 * Deleting a recording re-fetches the list via a reload counter.
 */
export default function Videos() {
  const navigate = useNavigate();
  const client   = useApiClient();

  const [filter, setFilter] = useState<FilterValue>('all');

  /**
   * Incrementing counter that triggers a re-fetch via useAsync
   * whenever a recording is deleted.
   */
  const [reload, setReload] = useState(0);

  const { data, loading } = useAsync(
    () => fetchVideos(client, 0, FETCH_LIMIT),
    [reload],
  );

  /**
   * Deletes a recording after user confirmation, then re-fetches the list.
   * stopPropagation prevents the card's onClick (navigate) from also firing.
   */
  async function handleDelete(e: MouseEvent, id: string) {
    e.stopPropagation();

    if (!confirm('Delete this recording?')) {
      return;
    }

    await deleteVideo(client, id);
    setReload(n => n + 1);
  }

  if (loading) {
    return (
      <LoadingScreen message="LOADING RECORDINGS…" />
    );
  }

  const allVideos: Video[] = data?.videos ?? [];
  const visible = filter === 'all'
    ? allVideos
    : allVideos.filter(v => v.trigger === filter);

  return (
    <div className={styles.root}>

      {/* HEADER */}
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>RECORDINGS</h1>
          <p className={styles.sub}>{data?.total ?? 0} total incidents stored</p>
        </div>
      </div>

      {/* FILTER BUTTONS */}
      <div className={styles.filters}>
        {FILTERS.map(f => (
          <button
            key={f}
            className={`${styles.filterBtn} ${filter === f ? styles.filterActive : ''}`}
            onClick={() => setFilter(f)}
          >
            {f.toUpperCase()}
          </button>
        ))}
      </div>

      {/* CONTENT */}
      {visible.length === 0 ? (
        <EmptyState
          icon={<span style={{ fontSize: '40px' }}>◈</span>}
          title="NO RECORDINGS FOUND"
          sub="Upload a recording or adjust your filter."
        />
      ) : (
        <div className={styles.grid}>
          {visible.map(v => {
            const meta = TRIGGER_META[v.trigger];
            const Icon = meta.icon;

            return (
              <div
                key={v.video_id}
                className={styles.card}
                onClick={() => navigate(`/videos/${v.video_id}`)}
              >
                {/* THUMBNAIL */}
                <div className={styles.thumb}>
                  <div className={styles.thumbBg} />

                  <Play size={24} className={styles.playIcon} />

                  <div
                    className={styles.triggerTag}
                    style={{ '--c': meta.color } as React.CSSProperties}
                  >
                    <Icon size={10} />
                    {meta.label}
                  </div>

                  {v.duration_seconds != null && (
                    <div className={styles.duration}>
                      {formatDuration(v.duration_seconds)}
                    </div>
                  )}
                </div>

                {/* CARD BODY */}
                <div className={styles.cardBody}>
                  <div className={styles.filename}>
                    {v.filename}
                  </div>

                  <div className={styles.metaRow}>
                    <span className={styles.metaItem}>
                      {new Date(v.recorded_at).toLocaleDateString()}
                    </span>
                    <span className={styles.metaItem}>
                      {new Date(v.recorded_at).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                </div>

                {/* DELETE BUTTON */}
                <button
                  className={styles.deleteBtn}
                  onClick={e => handleDelete(e, v.video_id)}
                  title="Delete"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            );
          })}
        </div>
      )}

    </div>
  );
}
