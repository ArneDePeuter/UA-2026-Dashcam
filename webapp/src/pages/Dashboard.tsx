import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, Mic, Camera, Clock, type LucideIcon } from 'lucide-react';

import { fetchVideos } from '../lib/api';
import type { Video, VideoListResponse, Trigger } from '../types/videoTypes';
import styles from './Dashboard.module.css';


interface TriggerMeta {
  icon: LucideIcon;
  label: string;
  color: string;
}

const TRIGGER_META: Record<Trigger, TriggerMeta> = {
  crash: {
    icon: AlertTriangle,
    label: 'CRASH DETECTED',
    color: 'var(--red)',
  },
  voice: {
    icon: Mic,
    label: 'VOICE TRIGGER',
    color: 'var(--yellow)',
  },
};

type TriggerBadgeProps = {
  trigger: Trigger;
};

function TriggerBadge({ trigger }: TriggerBadgeProps) {
  const { icon: Icon, label, color } = TRIGGER_META[trigger];

  const style = {
    '--c': color,
  } as React.CSSProperties;

  return (
      <span className={styles.badge} style={style}>
      <Icon size={10} />
        {label}
    </span>
  );
}

type StatCardProps = {
  label: string;
  value: string | number;
  sub?: string;
};

function StatCard({ label, value, sub }: StatCardProps) {
  return (
      <div className={styles.statCard}>
        <div className={styles.statValue}>{value}</div>
        <div className={styles.statLabel}>{label}</div>
        {sub && <div className={styles.statSub}>{sub}</div>}
      </div>
  );
}

export default function Dashboard() {
  // states
  const [data, setData] = useState<VideoListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  // hooks
  const navigate = useNavigate();

  // retrieve videos on mount
  useEffect(() => {
    fetchVideos(0, 100)
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  // loading screen
  if (loading) {
    return (
        <div className={styles.loading}>
          LOADING…
        </div>
    );
  }

  // no data to display
  if (!data)   {
    return (
        <div className={styles.loading}>
          Failed to load data.
        </div>
    );
  }

  // Videos, counts and latests videos to show
  const videos: Video[] = data.videos;
  const crashCount= videos.filter(v => v.trigger === 'crash').length;
  const manualCount= videos.filter(v => v.trigger !== 'crash').length;
  const latestVideos = videos.slice(0, 5);

  return (
      <div className={styles.root}>

        {/* HEADER */}

        <div className={styles.header}>
          <div>
            <h1 className={styles.title}>OVERVIEW</h1>
            <p className={styles.sub}>
              Incident summary and recent activity
            </p>
          </div>

          <div className={styles.headerRight}>
            <Camera size={14} />
            <span className={styles.mono}>
            {data.total} RECORDINGS STORED
          </span>
          </div>
        </div>


        {/* STATS */}

        <div className={styles.stats}>
          <StatCard
              label="TOTAL INCIDENTS"
              value={data.total}
          />

          <StatCard
              label="CRASH DETECTED"
              value={crashCount}
              sub={
                data.total
                    ? `${Math.round((crashCount / data.total) * 100)}% of events`
                    : '—'
              }
          />

          <StatCard
              label="MANUAL TRIGGERS"
              value={manualCount}
          />
        </div>


        {/* RECENT RECORDINGS */}

        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>
            <Clock size={14} />
            RECENT RECORDINGS
          </h2>

          {latestVideos.length === 0 ? (
              <div className={styles.empty}>
                No recordings yet.
              </div>
          ) : (
              <table className={styles.table}>
                <thead>
                <tr>
                  <th>TRIGGER</th>
                  <th>DATE / TIME</th>
                  <th>LOCATION</th>
                  <th>SPEED</th>
                  <th>FILE</th>
                  <th />
                </tr>
                </thead>

                <tbody>
                {latestVideos.map((v) => (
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
                        {v.speed_kmh != null ?
                            `${Math.round(v.speed_kmh)} km/h`
                              :
                            <span className={styles.faint}>—</span>}
                      </td>

                      <td className={`${styles.mono} ${styles.filename}`}>
                        {v.filename}
                      </td>

                      <td>
                        <button className={styles.viewBtn}>
                          VIEW →
                        </button>
                      </td>
                    </tr>
                ))}
                </tbody>
              </table>
          )}

          {data.total > 5 && (
              <button
                  className={styles.allBtn}
                  onClick={() => navigate('/videos')}
              >
                VIEW ALL {data.total} RECORDINGS →
              </button>
          )}

        </div>
      </div>
  );
}
