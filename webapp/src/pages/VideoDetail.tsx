import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft, MapPin, Gauge, Activity, Clock, Trash2, ExternalLink,
} from 'lucide-react';

import { fetchVideo, deleteVideo } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { TRIGGER_META } from '../components/ui/TriggerBadge';
import { LoadingScreen } from '../components/ui/LoadingScreen';
import type { Video } from '../types/videoTypes';
import styles from './VideoDetail.module.css';


// ── Helpers ───────────────────────────────────────────────────────────────────

/**
 * Computes the 3-axis acceleration magnitude (in g).
 * Returns null if any axis value is missing.
 */
function calcAccelMagnitude(v: Video): number | null {
  if (v.accel_x == null || v.accel_y == null || v.accel_z == null) {
    return null;
  }

  return Math.sqrt(v.accel_x ** 2 + v.accel_y ** 2 + v.accel_z ** 2);
}

/**
 * Maps an acceleration magnitude to a human-readable severity label.
 * Thresholds: < 1.5 g = LOW, < 3 g = MODERATE, ≥ 3 g = HIGH.
 */
function severityLabel(g: number): string {
  if (g < 1.5) {
    return 'LOW';
  }

  if (g < 3) {
    return 'MODERATE';
  }

  return 'HIGH';
}

/**
 * Formats an acceleration axis value for display (e.g. "-2.400 g").
 * Returns null when the value is null so DataRow can render "—".
 */
function formatAccel(val: number | null): string | null {
  if (val == null) {
    return null;
  }

  return `${val.toFixed(3)} g`;
}


// ── Sub-components ────────────────────────────────────────────────────────────

interface DataRowProps {
  label: string;
  value?: string | null;
  /** When true, renders the value in monospace font. Defaults to true. */
  mono?: boolean;
}

/**
 * A single labelled data row inside a sensor panel.
 * Renders "—" when value is null or undefined.
 */
function DataRow({ label, value, mono = true }: DataRowProps) {
  return (
    <div className={styles.dataRow}>
      <span className={styles.dataLabel}>
        {label}
      </span>

      <span className={`${styles.dataValue} ${mono ? styles.mono : ''}`}>
        {value ?? '—'}
      </span>
    </div>
  );
}


interface PanelProps {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}

/**
 * Labelled info panel with a top title row containing an icon and a heading.
 * Used to group related sensor data rows in the right column.
 */
function Panel({ icon, title, children }: PanelProps) {
  return (
    <div className={styles.panel}>
      <div className={styles.panelTitle}>
        {icon}
        {title}
      </div>

      {children}
    </div>
  );
}


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Video detail page — shows the video player alongside all sensor metadata.
 * Sensor data is grouped into panels: event data, location, motion, severity.
 * The delete button permanently removes the recording and returns to /videos.
 */
export default function VideoDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const client   = useApiClient();

  const { data: video, loading } = useAsync(
    () => (id ? fetchVideo(client, id) : Promise.reject(new Error('No id'))),
    [id],
  );

  /** Deletes the current recording after confirmation and navigates back. */
  async function handleDelete() {
    if (!id || !confirm('Permanently delete this recording?')) {
      return;
    }

    await deleteVideo(client, id);
    navigate('/videos');
  }

  if (loading) {
    return (
      <LoadingScreen />
    );
  }

  if (!video) {
    return (
      <LoadingScreen message="Recording not found." />
    );
  }

  const { icon: Icon, label, color } = TRIGGER_META[video.trigger];
  const accelMag = calcAccelMagnitude(video);

  return (
    <div className={styles.root}>

      {/* TOP BAR */}
      <div className={styles.topBar}>
        <button className={styles.back} onClick={() => navigate(-1)}>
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

        <button className={styles.deleteBtn} onClick={handleDelete}>
          <Trash2 size={14} />
          DELETE
        </button>
      </div>

      {/* HEADER */}
      <h1 className={styles.filename}>{video.filename}</h1>
      <p className={styles.recorded}>
        Recorded {new Date(video.recorded_at).toLocaleString()} ·{' '}
        Uploaded {new Date(video.created_at).toLocaleString()}
      </p>

      <div className={styles.layout}>

        {/* VIDEO PLAYER COLUMN */}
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
              <div className={styles.notesText}>{video.notes}</div>
            </div>
          )}
        </div>

        {/* SENSOR DATA COLUMN */}
        <div className={styles.infoCol}>

          <Panel icon={<Clock size={13} />} title="EVENT DATA">
            <DataRow label="VIDEO ID" value={video.video_id} />
            <DataRow label="FILENAME" value={video.filename} />
            <DataRow label="TRIGGER"  value={video.trigger.toUpperCase()} />
            <DataRow
              label="DURATION"
              value={video.duration_seconds != null
                ? `${video.duration_seconds.toFixed(1)}s`
                : null
              }
            />
          </Panel>

          <Panel icon={<MapPin size={13} />} title="LOCATION">
            <DataRow label="LATITUDE"  value={video.latitude?.toFixed(6)} />
            <DataRow label="LONGITUDE" value={video.longitude?.toFixed(6)} />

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
          </Panel>

          <Panel icon={<Gauge size={13} />} title="MOTION DATA">
            <DataRow
              label="SPEED"
              value={video.speed_kmh != null
                ? `${Math.round(video.speed_kmh)} km/h`
                : null
              }
            />
            <DataRow label="ACCEL X"   value={formatAccel(video.accel_x)} />
            <DataRow label="ACCEL Y"   value={formatAccel(video.accel_y)} />
            <DataRow label="ACCEL Z"   value={formatAccel(video.accel_z)} />
            <DataRow
              label="MAGNITUDE"
              value={accelMag != null ? `${accelMag.toFixed(2)} g` : null}
            />
          </Panel>

          {accelMag != null && (
            <Panel icon={<Activity size={13} />} title="IMPACT SEVERITY">
              <div className={styles.severityBar}>
                <div
                  className={styles.severityFill}
                  style={{ width: `${Math.min(100, (accelMag / 5) * 100)}%` }}
                />
              </div>

              <div className={styles.severityLabel}>
                {severityLabel(accelMag)} — {accelMag.toFixed(2)} g
              </div>
            </Panel>
          )}

        </div>
      </div>
    </div>
  );
}
