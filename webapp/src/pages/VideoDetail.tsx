import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft, AlertTriangle, Mic, MapPin, Gauge,
  Activity, Clock, Trash2, ExternalLink, type LucideIcon,
} from 'lucide-react';

import { fetchVideo, deleteVideo } from '../lib/api';
import type { Video, Trigger } from '../types/videoTypes';
import styles from './VideoDetail.module.css';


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

type DataRowProps = {
  label: string;
  value?: string | null;
  mono?: boolean;
};

function DataRow({ label, value, mono = true }: DataRowProps) {
  return (
      <div className={styles.dataRow}>
        <span className={styles.dataLabel}>{label}</span>

        <span className={`${styles.dataValue} ${mono ? styles.mono : ''}`}>
        {value ?? '—'}
      </span>
      </div>
  );
}

export default function VideoDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [video, setVideo] = useState<Video | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;

    fetchVideo(id)
        .then((v) => {
          setVideo(v);
          setLoading(false);
        })
        .catch(() => setLoading(false));
  }, [id]);

  async function handleDelete() {
    if (!id || !confirm('Permanently delete this recording?')) {
      return;
    }

    await deleteVideo(id);
    navigate('/videos');
  }

  if (loading) {
    return <div className={styles.loading}>LOADING…</div>;
  }

  if (!video) {
    return <div className={styles.loading}>Recording not found.</div>;
  }

  const { icon: Icon, label, color } = TRIGGER_META[video.trigger];

  const accelMag =
      video.accel_x != null &&
      video.accel_y != null &&
      video.accel_z != null
          ? Math.sqrt(
              video.accel_x ** 2 +
              video.accel_y ** 2 +
              video.accel_z ** 2
          )
          : null;

  function severityLabel(g: number): string {
    if (g < 1.5) return 'LOW';
    if (g < 3) return 'MODERATE';
    return 'HIGH';
  }

  return (
      <div className={styles.root}>
        {/* TOP BAR */}

        <div className={styles.topBar}>
          <button
              className={styles.back}
              onClick={() => navigate(-1)}
          >
            <ArrowLeft size={14} />
            BACK
          </button>

          <div
              className={styles.trigger}
              style={{ '--c': color } as React.CSSProperties}
          >
            <Icon size={14} />
            {label}
          </div>

          <button
              className={styles.deleteBtn}
              onClick={handleDelete}
          >
            <Trash2 size={14} />
            DELETE
          </button>
        </div>


        {/* HEADER */}

        <h1 className={styles.filename}>{video.filename}</h1>

        <p className={styles.recorded}>
          Recorded {new Date(video.recorded_at).toLocaleString()} ·
          Uploaded {new Date(video.created_at).toLocaleString()}
        </p>


        <div className={styles.layout}>

          {/* VIDEO PLAYER */}

          <div className={styles.playerCol}>
            <div className={styles.player}>
              {video.stream_url ? (
                  <video
                      className={styles.video}
                      controls
                      src={video.stream_url}
                      preload="metadata"
                  />
              ) : (
                  <div className={styles.noVideo}>
                    <div className={styles.noVideoIcon}>◈</div>
                    <div>NO STREAM AVAILABLE</div>
                  </div>
              )}
            </div>

            {video.stream_url && (
                <a
                    href={video.stream_url}
                    target="_blank"
                    rel="noreferrer"
                    className={styles.downloadBtn}
                >
                  <ExternalLink size={13} />
                  OPEN ORIGINAL FILE
                </a>
            )}

            {video.notes && (
                <div className={styles.notes}>
                  <div className={styles.notesLabel}>NOTES</div>
                  <div className={styles.notesText}>
                    {video.notes}
                  </div>
                </div>
            )}
          </div>


          {/* SENSOR DATA */}

          <div className={styles.infoCol}>

            {/* EVENT DATA */}

            <div className={styles.panel}>
              <div className={styles.panelTitle}>
                <Clock size={13} />
                EVENT DATA
              </div>

              <DataRow label="VIDEO ID" value={video.video_id} />
              <DataRow label="FILENAME" value={video.filename} />
              <DataRow label="TRIGGER" value={video.trigger.toUpperCase()} />

              <DataRow
                  label="DURATION"
                  value={
                    video.duration_seconds != null
                        ? `${video.duration_seconds.toFixed(1)}s`
                        : null
                  }
              />
            </div>


            {/* LOCATION */}

            <div className={styles.panel}>
              <div className={styles.panelTitle}>
                <MapPin size={13} />
                LOCATION
              </div>

              <DataRow
                  label="LATITUDE"
                  value={video.latitude?.toFixed(6)}
              />

              <DataRow
                  label="LONGITUDE"
                  value={video.longitude?.toFixed(6)}
              />

              {video.latitude != null && video.longitude != null && (
                  <a
                      className={styles.mapsLink}
                      href={`https://www.openstreetmap.org/?mlat=${video.latitude}&mlon=${video.longitude}&zoom=16`}
                      target="_blank"
                      rel="noreferrer"
                  >
                    <ExternalLink size={11} />
                    VIEW ON MAP
                  </a>
              )}
            </div>


            {/* MOTION DATA */}

            <div className={styles.panel}>
              <div className={styles.panelTitle}>
                <Gauge size={13} />
                MOTION DATA
              </div>

              <DataRow
                  label="SPEED"
                  value={
                    video.speed_kmh != null
                        ? `${Math.round(video.speed_kmh)} km/h`
                        : null
                  }
              />

              <DataRow
                  label="ACCEL X"
                  value={
                    video.accel_x != null
                        ? `${video.accel_x.toFixed(3)} g`
                        : null
                  }
              />

              <DataRow
                  label="ACCEL Y"
                  value={
                    video.accel_y != null
                        ? `${video.accel_y.toFixed(3)} g`
                        : null
                  }
              />

              <DataRow
                  label="ACCEL Z"
                  value={
                    video.accel_z != null
                        ? `${video.accel_z.toFixed(3)} g`
                        : null
                  }
              />

              <DataRow
                  label="MAGNITUDE"
                  value={
                    accelMag != null
                        ? `${accelMag.toFixed(2)} g`
                        : null
                  }
              />
            </div>


            {/* IMPACT SEVERITY */}

            {accelMag != null && (
                <div className={styles.panel}>
                  <div className={styles.panelTitle}>
                    <Activity size={13} />
                    IMPACT SEVERITY
                  </div>

                  <div className={styles.severityBar}>
                    <div
                        className={styles.severityFill}
                        style={{
                          width: `${Math.min(100, (accelMag / 5) * 100)}%`,
                        }}
                    />
                  </div>

                  <div className={styles.severityLabel}>
                    {severityLabel(accelMag)} — {accelMag.toFixed(2)} g
                  </div>
                </div>
            )}

          </div>
        </div>
      </div>
  );
}