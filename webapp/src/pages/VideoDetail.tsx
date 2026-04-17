import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft, MapPin, Activity, Clock, Gauge,
  ExternalLink, Pencil, Check, X,
} from 'lucide-react';

import { fetchVideo, updateVideo } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { TriggerBadge } from '../components/ui/TriggerBadge';
import { LoadingScreen } from '../components/ui/LoadingScreen';
import styles from './VideoDetail.module.css';


// ── Helpers ───────────────────────────────────────────────────────────────────

function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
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
  const { deviceId, eventId } = useParams<{ deviceId: string; eventId: string }>();
  const navigate = useNavigate();
  const client   = useApiClient();

  const [reload, setReload] = useState(0);

  const { data: video, loading } = useAsync(
    () => (deviceId && eventId
        ? fetchVideo(client, deviceId, eventId)
        : Promise.reject(new Error('Missing route params'))
    ),
    [deviceId, eventId, reload],
  );

  // ── Authenticated blob URLs for video and thumbnail ──────────────────────────
  // <video> and <img> tags cannot send an Authorization header, so we fetch
  // the binary through the API client and hand the element a local blob URL.
  const [videoSrc, setVideoSrc] = useState<string | null>(null);
  const prevVideoUrl = useRef<string | null>(null);

  useEffect(() => {
    if (!video?.video) {
      setVideoSrc(null);
      return;
    }

    const base = import.meta.env.VITE_API_BASE_URL as string;
    const url = new URL(video.video.video_url);
    let path = url.pathname.startsWith(base) ? url.pathname.slice(base.length) : url.pathname;
    const videoPath= path + url.search;

    let cancelled = false;

    async function loadBlobs() {
      try {
        const vUrl = await client.requestBlob(videoPath);
        if (!cancelled) {
          if (prevVideoUrl.current) {
            URL.revokeObjectURL(prevVideoUrl.current);
          }
          prevVideoUrl.current = vUrl;
          setVideoSrc(vUrl);
        }
      } catch {
        // video unavailable — leave null so the "no stream" placeholder shows
      }
    }

    loadBlobs();

    return () => { cancelled = true; };
  }, [video?.video?.video_url]);

  // ── Name editing ────────────────────────────────────────────────────────────
  const [editingFilename, setEditingFilename] = useState(false);
  const [filenameDraft, setFilenameDraft]     = useState('');

  function startEditFilename() {
    setFilenameDraft(video?.name ?? '');
    setEditingFilename(true);
  }

  function cancelEditFilename() {
    setEditingFilename(false);
  }

  async function confirmEditFilename() {
    if (!deviceId || !eventId) {
      return;
    }
    await updateVideo(client, deviceId, eventId, { name: filenameDraft.trim() || null });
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

  // ── Notes editing ────────────────────────────────────────────────────────────
  const [editingNotes, setEditingNotes] = useState(false);
  const [notesDraft, setNotesDraft]     = useState('');

  function startEditNotes() {
    setNotesDraft(video?.notes ?? '');
    setEditingNotes(true);
  }

  function cancelEditNotes() { setEditingNotes(false); }

  async function confirmEditNotes() {
    if (!deviceId || !eventId) {
      return;
    }
    await updateVideo(client, deviceId, eventId, { notes: notesDraft.trim() || null });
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

  if (loading) {
    return <LoadingScreen />;
  }
  if (!video) {
    return <LoadingScreen message="Recording not found." />;
  }

  return (
    <div className={styles.root}>

      {/* TOP BAR */}
      <div className={styles.topBar}>
        <button className={styles.back} onClick={() => navigate(-1)}>
          <ArrowLeft size={14} />
          BACK
        </button>

        <TriggerBadge reason={video.reason} className={styles.trigger} />
      </div>

      {/* HEADER — editable name */}
      <div className={styles.headerRow}>
        {editingFilename ? (
          <div className={styles.filenameEditRow}>
            <input
              className={styles.filenameInput}
              value={filenameDraft}
              onChange={e => setFilenameDraft(e.target.value)}
              onKeyDown={handleTitleKeyDown}
              placeholder={video.event_id}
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
              {video.name ?? video.event_id}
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
        Recorded {new Date(video.timestamp_ms).toLocaleString()} ·{' '}
        Uploaded {new Date(video.received_at).toLocaleString()}
      </p>

      <div className={styles.layout}>

        {/* VIDEO PLAYER COLUMN */}
        <div className={styles.playerCol}>
          <div className={styles.player}>
            {videoSrc ? (
              <video
                className={styles.video}
                controls
                src={videoSrc}
                preload="metadata"
              />
            ) : (
              <div className={styles.noVideo}>
                <div className={styles.noVideoIcon}>◈</div>
                <div>NO STREAM AVAILABLE</div>
              </div>
            )}
          </div>

          {video.video && (
            <a
              href={video.video.video_url}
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
            <DataRow label="EVENT ID"  value={video.event_id} />
            <DataRow label="DEVICE ID" value={video.device_id} />
            <DataRow label="REASON"    value={video.reason.toUpperCase()} />
            {video.video && (
              <DataRow label="FILE SIZE" value={formatBytes(video.video.file_size_bytes)} />
            )}
          </Panel>

          <Panel icon={<MapPin size={13} />} title="LOCATION">
            <DataRow
              label="GPS"
              value={video.gps
                ? `${video.gps.sample_count} samples recorded`
                : null
              }
            />
            {video.gps && (
              <DataRow
                label="UPLOADED"
                value={new Date(video.gps.uploaded_at).toLocaleString()}
                mono={false}
              />
            )}
          </Panel>

          <Panel icon={<Gauge size={13} />} title="ACCELEROMETER">
            <DataRow
              label="SAMPLES"
              value={video.accelerometer
                ? String(video.accelerometer.sample_count)
                : null
              }
            />
            {video.accelerometer && (
              <DataRow
                label="UPLOADED"
                value={new Date(video.accelerometer.uploaded_at).toLocaleString()}
                mono={false}
              />
            )}
          </Panel>

          {video.video && (
            <Panel icon={<Activity size={13} />} title="VIDEO">
              <DataRow label="SIZE"     value={formatBytes(video.video.file_size_bytes)} />
              <DataRow
                label="UPLOADED"
                value={new Date(video.video.uploaded_at).toLocaleString()}
                mono={false}
              />
            </Panel>
          )}

        </div>
      </div>
    </div>
  );
}