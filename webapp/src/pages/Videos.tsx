import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Play } from 'lucide-react';

import { fetchVideos, videoPath } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { TriggerBadge } from '../components/ui/TriggerBadge';
import { LoadingScreen, EmptyState } from '../components/ui/LoadingScreen';
import type { CrashDetail } from '../types/videoTypes';
import styles from './Videos.module.css';


// ── Constants ─────────────────────────────────────────────────────────────────

/** Maximum number of videos fetched in a single request. */
const FETCH_LIMIT = 200;


// ── Helpers ───────────────────────────────────────────────────────────────────

/**
 * Formats a file size in bytes as a human-readable string.
 * @example formatBytes(1048576) → "1.0 MB"
 */
function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Videos page — shows all recordings with video as a grid of cards.
 * Each card navigates to the detail page at /videos/{device_id}/{event_id}.
 */
export default function Videos() {
  const navigate = useNavigate();
  const client   = useApiClient();

  /**
   * Incrementing counter that triggers a re-fetch via useAsync
   * whenever the list needs to be refreshed.
   */
  const [reload] = useState(0);

  const { data, loading } = useAsync(
    () => fetchVideos(client, 0, FETCH_LIMIT),
    [reload],
  );

  if (loading) {
    return (
      <LoadingScreen message="LOADING RECORDINGS…" />
    );
  }

  const allVideos: CrashDetail[] = data?.videos ?? [];

  return (
    <div className={styles.root}>

      {/* HEADER */}
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>RECORDINGS</h1>
          <p className={styles.sub}>{data?.total ?? 0} total incidents stored</p>
        </div>
      </div>

      {/* CONTENT */}
      {allVideos.length === 0 ? (
        <EmptyState
          icon={<span style={{ fontSize: '40px' }}>◈</span>}
          title="NO RECORDINGS FOUND"
          sub="No crash events with video have been uploaded yet."
        />
      ) : (
        <div className={styles.grid}>
          {allVideos.map(v => (
            <div
              key={`${v.device_id}/${v.event_id}`}
              className={styles.card}
              onClick={() => navigate(videoPath(v.device_id, v.event_id))}
            >
              {/* THUMBNAIL */}
              <div className={styles.thumb}>
                {v.video?.thumbnail_url ? (
                  <img
                    src={v.video.thumbnail_url}
                    alt="thumbnail"
                    className={styles.thumbBg}
                    style={{ objectFit: 'cover', width: '100%', height: '100%' }}
                  />
                ) : (
                  <div className={styles.thumbBg} />
                )}

                <Play size={24} className={styles.playIcon} />

                <TriggerBadge reason={v.reason} className={styles.triggerTag} />

                {v.video && (
                  <div className={styles.duration}>
                    {formatBytes(v.video.file_size_bytes)}
                  </div>
                )}
              </div>

              {/* CARD BODY */}
              <div className={styles.cardBody}>
                <div className={styles.filename}>
                  {v.name ?? v.event_id}
                </div>

                <div className={styles.metaRow}>
                  <span className={styles.metaItem}>
                    {new Date(v.timestamp_ms).toLocaleDateString()}
                  </span>
                  <span className={styles.metaItem}>
                    {new Date(v.timestamp_ms).toLocaleTimeString([], {
                      hour:   '2-digit',
                      minute: '2-digit',
                    })}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

    </div>
  );
}
