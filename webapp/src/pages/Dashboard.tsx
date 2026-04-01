import { useNavigate } from 'react-router-dom';
import { Camera, Clock } from 'lucide-react';

import { fetchVideos } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { StatCard } from '../components/ui/StatCard';
import { RecordingsTable } from '../components/ui/RecordingsTable';
import { LoadingScreen } from '../components/ui/LoadingScreen';
import styles from './Dashboard.module.css';


// ── Constants ─────────────────────────────────────────────────────────────────

/** Number of recent recordings shown in the preview table. */
const RECENT_LIMIT = 5;

/** Maximum number of videos fetched for the dashboard summary. */
const FETCH_LIMIT = 100;


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Dashboard page — the default landing view after login.
 * Shows aggregate stats (total, crash, voice counts) and a preview of
 * the five most recent recordings. Navigates to /videos for the full list.
 */
export default function Dashboard() {
  const navigate = useNavigate();
  const client   = useApiClient();

  const { data, loading } = useAsync(
    () => fetchVideos(client, 0, FETCH_LIMIT),
    [],
  );

  if (loading) {
    return (
      <LoadingScreen />
    );
  }

  if (!data) {
    return (
      <LoadingScreen message="Failed to load data." />
    );
  }

  const { videos, total } = data;
  const crashCount = videos.filter(v => v.trigger === 'crash').length;
  const voiceCount = videos.filter(v => v.trigger === 'voice').length;

  return (
    <div className={styles.root}>

      {/* HEADER */}
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>OVERVIEW</h1>
          <p className={styles.sub}>Incident summary and recent activity</p>
        </div>

        <div className={styles.headerRight}>
          <Camera size={14} />
          <span className={styles.mono}>{total} RECORDINGS STORED</span>
        </div>
      </div>

      {/* STATS */}
      <div className={styles.stats}>
        <StatCard label="TOTAL INCIDENTS" value={total} />
        <StatCard label="CRASH DETECTED"  value={crashCount} />
        <StatCard label="VOICE TRIGGERED" value={voiceCount} />
      </div>

      {/* RECENT RECORDINGS */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>
          <Clock size={14} />
          RECENT RECORDINGS
        </h2>

        {videos.length === 0 ? (
          <div className={styles.empty}>
            No recordings yet.
          </div>
        ) : (
          <RecordingsTable
            videos={videos}
            limit={RECENT_LIMIT}
            total={total}
            onViewAll={() => navigate('/videos')}
          />
        )}
      </div>

    </div>
  );
}
