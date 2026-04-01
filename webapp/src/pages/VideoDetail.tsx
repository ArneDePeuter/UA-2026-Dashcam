import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft, MapPin, Gauge, Activity, Clock, Trash2, ExternalLink,
  Pencil, Check, X,
} from 'lucide-react';

import { fetchVideo, deleteVideo, updateVideo } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { TRIGGER_META } from '../components/ui/triggerMeta';
import { LoadingScreen } from '../components/ui/LoadingScreen';
import type { Video } from '../types/videoTypes';
import styles from './VideoDetail.module.css';


// ── Helpers ───────────────────────────────────────────────────────────────────

function calcAccelMagnitude(v: Video): number | null {
  if (v.accel_x == null || v.accel_y == null || v.accel_z == null) {
    return null;
  }
  return Math.sqrt(v.accel_x ** 2 + v.accel_y ** 2 + v.accel_z ** 2);
}

function severityLabel(g: number): string {
  if (g < 1.5) return 'LOW';
  if (g < 3)   return 'MODERATE';
  return 'HIGH';
}

function formatAccel(val: number | null): string | null {
  if (val == null) return null;
  return `${val.toFixed(3)} g`;
}


// ── Sub-components ────────────────────────────────────────────────────────────

interface DataRowProps {
  label: string;
  value?: string | null;
  mono?: boolean;
}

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

interface PanelProps {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}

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

export default function VideoDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const client = useApiClient();

  const [reload, setReload] = useState(0);

  const { data: video, loading } = useAsync(
    () => (id ? fetchVideo(client, id) : Promise.reject(new Error('No id'))),
    [id, reload],
  );

  // ── Filename editing ────────────────────────────────────────────────────────
  const [editingFilename, setEditingFilename] = useState(false);
  const [filenameDraft, setFilenameDraft] = useState('');

  function startEditFilename() {
    setFilenameDraft(video?.filename ?? '');
    setEditingFilename(true);
  }

  function cancelEditFilename() {
    setEditingFilename(false);
  }

  async function confirmEditFilename() {
    if (!id) {
      return;
    }
    await updateVideo(client, id, { filename: filenameDraft.trim() });
    setEditingFilename(false);
    setReload(n => n + 1);
  }

  function handleTitleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter') {
      confirmEditFilename();
    }
    if (e.key === 'Escape') {
      cancelEditFilename();
    }
  }

  // ── Notes editing ────────────────────────────────────────────────────────
  const [editingNotes, setEditingNotes] = useState(false);
  const [notesDraft, setNotesDraft]   = useState('');

  function startEditNotes() {
    setNotesDraft(video?.notes ?? '');
    setEditingNotes(true);
  }

  function cancelEditNotes() { setEditingNotes(false); }

  async function confirmEditNotes() {
    if (!id) {
      return;
    }
    await updateVideo(client, id, { notes: notesDraft.trim() || null });
    setEditingNotes(false);
    setReload(n => n + 1);
  }

  function handleNotesKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Escape') {
      cancelEditNotes();
    }
    if (e.key === 'Enter' && e.ctrlKey) {
      confirmEditNotes();
    }
  }

  // ── Delete ───────────────────────────────────────────────────────────────
  async function handleDelete() {
    if (!id || !confirm('Permanently delete this recording?')) {
      return;
    }
    await deleteVideo(client, id);
    navigate('/videos');
  }

  if (loading) {
    return <LoadingScreen/>;
  }
  if (!video) {
    return <LoadingScreen message="Recording not found."/>;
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

      {/* HEADER — editable filename */}
      <div className={styles.headerRow}>
        {editingFilename ? (
          <div className={styles.filenameEditRow}>
            <input
              className={styles.filenameInput}
              value={filenameDraft}
              onChange={e => setFilenameDraft(e.target.value)}
              onKeyDown={handleTitleKeyDown}
              placeholder={video.filename}
              autoFocus
            />
            <button
              className={styles.editIconBtn}
              onClick={confirmEditFilename}
              title="Save"
            >
              <Check size={14} />
            </button>
            <button
              className={styles.editIconBtn}
              onClick={cancelEditFilename}
              title="Cancel"
            >
              <X size={14} />
            </button>
          </div>
        ) : (
          <div className={styles.filenameRow}>
            <h1 className={styles.filename}>
              {video.filename}
            </h1>
            <button
              className={styles.editIconBtn}
              onClick={startEditFilename}
              title="Edit title"
            >
              <Pencil size={13} />
            </button>
          </div>
        )}
      </div>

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

          {/* NOTES — editable */}
          <div className={styles.notes}>
            <div className={styles.notesHeader}>
              <span className={styles.notesLabel}>NOTES</span>
              {!editingNotes && (
                <button
                  className={styles.editIconBtn}
                  onClick={startEditNotes}
                  title="Edit notes"
                >
                  <Pencil size={11} />
                </button>
              )}
            </div>

            {editingNotes ? (
              <div className={styles.notesEditArea}>
                <textarea
                  className={styles.notesTextarea}
                  value={notesDraft}
                  onChange={e => setNotesDraft(e.target.value)}
                  onKeyDown={handleNotesKeyDown}
                  placeholder="Add a note..."
                  rows={4}
                  autoFocus
                />
                <div className={styles.notesEditActions}>
                  <button
                    className={styles.notesConfirmBtn}
                    onClick={confirmEditNotes}
                  >
                    <Check size={12} />
                    SAVE
                  </button>
                  <button
                    className={styles.notesCancelBtn}
                    onClick={cancelEditNotes}
                  >
                    <X size={12} />
                    CANCEL
                  </button>
                </div>
              </div>
            ) : (
              <div className={styles.notesText}>
                {video.notes ?? <span className={styles.notesEmpty}>No notes...</span>}
              </div>
            )}
          </div>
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
