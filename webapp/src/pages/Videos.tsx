import { useEffect, useState, type MouseEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, Mic, Trash2, Play, type LucideIcon } from 'lucide-react';

import { fetchVideos, deleteVideo } from '../lib/api';
import type { Video, VideoListResponse, Trigger } from '../types/videoTypes';
import styles from './Videos.module.css';


interface TriggerMeta {
  icon: LucideIcon;
  label: string;
  color: string;
}

const TRIGGER_META: Record<Trigger, TriggerMeta> = {
  crash:  { icon: AlertTriangle, label: 'CRASH',  color: 'var(--red)' },
  voice:  { icon: Mic,           label: 'VOICE',  color: 'var(--yellow)' },
};

type FilterValue = 'all' | Trigger;

export default function Videos() {
  const [data, setData] = useState<VideoListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<FilterValue>('all');
  const navigate = useNavigate();

  // Initial video fetching
  useEffect(() => {
    let mounted = true;

    async function loadInitial() {
      try {
        const data = await fetchVideos(0, 200);
        if (mounted) {
          setData(data);
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    }

    loadInitial();
    return () => { mounted = false }; // cleanup
  }, []);

  // Delete a video and reload videos
  async function handleDelete(e: MouseEvent, id: string) {
    e.stopPropagation();
    if (!confirm('Delete this recording?')) {
      return;
    }

    await deleteVideo(id);

    const data = await fetchVideos(0, 200);
    setData(data);
  }

  // Loading screen
  if (loading) {
    return (
        <div className={styles.loading}>
          LOADING RECORDINGS…
        </div>
    );
  }

  // Filter based on type of recording
  const videos: Video[] = (data?.videos ?? []).filter(
    v => filter === 'all' || v.trigger === filter,
  );

  return (
    <div className={styles.root}>
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>RECORDINGS</h1>
          <p className={styles.sub}>{data?.total ?? 0} total incidents stored</p>
        </div>
      </div>

      <div className={styles.filters}>
        {(['all', 'crash', 'manual', 'voice'] as FilterValue[]).map(f => (
          <button
            key={f}
            className={`${styles.filterBtn} ${filter === f ? styles.filterActive : ''}`}
            onClick={() => setFilter(f)}
          >
            {f.toUpperCase()}
          </button>
        ))}
      </div>

      {videos.length === 0 ? (
        <div className={styles.empty}>
          <div className={styles.emptyIcon}>◈</div>
          <div>NO RECORDINGS FOUND</div>
          <div className={styles.emptySub}>Upload a recording or adjust your filter.</div>
        </div>
      ) : (
        <div className={styles.grid}>
          {videos.map(v => {
            const meta = TRIGGER_META[v.trigger];
            const Icon = meta.icon;
            return (
              <div
                key={v.video_id}
                className={styles.card}
                onClick={() => navigate(`/videos/${v.video_id}`)}
              >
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
                      {Math.floor(v.duration_seconds / 60)}:
                      {String(Math.round(v.duration_seconds % 60)).padStart(2, '0')}
                    </div>
                  )}
                </div>

                <div className={styles.cardBody}>
                  <div className={styles.filename}>{v.filename}</div>
                  <div className={styles.metaRow}>
                    <span className={styles.metaItem}>
                      {new Date(v.recorded_at).toLocaleDateString()}
                    </span>
                    <span className={styles.metaItem}>
                      {new Date(v.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                </div>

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
