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
import type { AccelerometerSample, GpsSample } from '../types/videoTypes';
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


// ── AccelerometerChart ────────────────────────────────────────────────────────

/**
 * SVG time-series line chart for accelerometer magnitude (2-norm).
 *
 * Plots √(ax² + ay² + az²) over time as a colour-coded line:
 * each segment is interpolated from green (low) → yellow (mid) → red (high)
 * based on its normalised magnitude relative to the observed min/max.
 * A dashed reference line is drawn at 1 G (gravitational baseline) and the
 * peak sample is annotated with its exact G value.
 * All rendering is done with plain SVG — no charting library is required.
 *
 * @param samples - Array of accelerometer readings in recording order.
 */
function AccelerometerChart({ samples }: { samples: AccelerometerSample[] }) {
  if (samples.length === 0) return null;

  const W = 900;
  const H = 160;
  const PAD = { top: 14, right: 8, bottom: 28, left: 40 };
  const plotW = W - PAD.left - PAD.right;
  const plotH = H - PAD.top - PAD.bottom;

  const t0   = samples[0].timestamp_ms;
  const tMax = samples[samples.length - 1].timestamp_ms - t0;

  // Compute magnitude for every sample: ‖(ax, ay, az)‖₂
  const magnitudes = samples.map(s => Math.sqrt(s.ax ** 2 + s.ay ** 2 + s.az ** 2));

  const yMin = Math.min(...magnitudes);
  const yMax = Math.max(...magnitudes);
  const yPad = (yMax - yMin) * 0.08 || 0.5;
  const yLo  = Math.max(0, yMin - yPad);
  const yHi  = yMax + yPad;
  const yRange = yHi - yLo || 1;

  function xScale(ms: number) {
    return PAD.left + (tMax === 0 ? 0 : ((ms - t0) / tMax)) * plotW;
  }
  function yScale(v: number) {
    return PAD.top + (1 - (v - yLo) / yRange) * plotH;
  }

  /**
   * Map a normalised value in [0, 1] to a green→yellow→red hex colour.
   * Uses simple two-step linear interpolation in RGB space.
   */
  function severityColor(t: number): string {
    const r = t < 0.5
      ? Math.round(t * 2 * 255)          // 0→255  (green→yellow)
      : 255;                              // 255    (yellow→red)
    const g = t < 0.5
      ? 200                               // ~200   (keep green bright)
      : Math.round((1 - (t - 0.5) * 2) * 200); // 200→0 (yellow→red)
    const b = 0;
    return `rgb(${r},${g},${b})`;
  }

  // Pre-compute screen coordinates and colours for every sample
  const pts = samples.map((s, i) => ({
    x: xScale(s.timestamp_ms),
    y: yScale(magnitudes[i]),
    t: (magnitudes[i] - yLo) / yRange,   // normalised severity [0,1]
  }));

  // 1 G reference line (only when it falls inside the visible y range)
  const oneGY = yLo <= 1 && 1 <= yHi ? yScale(1) : null;

  // Y-axis tick labels (≈4 ticks)
  const yTicks: number[] = [];
  const yStep = yRange / 4;
  for (let i = 0; i <= 4; i++) yTicks.push(+(yLo + i * yStep).toFixed(2));

  // X-axis tick labels (seconds)
  const xTickCount = Math.min(6, samples.length);
  const xTicks: number[] = Array.from({ length: xTickCount }, (_, i) =>
    (tMax / 1000) * (i / (xTickCount - 1 || 1)),
  );

  // Peak magnitude annotation
  const peakMag = Math.max(...magnitudes);
  const peakIdx = magnitudes.indexOf(peakMag);
  const peakPt  = pts[peakIdx];

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className={styles.accelChart}
      aria-label="Accelerometer magnitude (G)"
    >
      {/* 1 G reference line */}
      {oneGY !== null && (
        <>
          <line
            x1={PAD.left} y1={oneGY} x2={W - PAD.right} y2={oneGY}
            stroke="rgba(255,255,255,0.15)" strokeWidth={1} strokeDasharray="4 3"
          />
          <text
            x={W - PAD.right - 2} y={oneGY - 3}
            textAnchor="end" fontSize={7} fill="rgba(255,255,255,0.3)"
          >
            1 G
          </text>
        </>
      )}

      {/*
        Colour-coded line segments.
        Each segment is a <line> between consecutive points, coloured by the
        average normalised magnitude of its two endpoints.
      */}
      {pts.slice(0, -1).map((p, i) => {
        const q    = pts[i + 1];
        const tAvg = (p.t + q.t) / 2;
        return (
          <line
            key={i}
            x1={p.x.toFixed(1)} y1={p.y.toFixed(1)}
            x2={q.x.toFixed(1)} y2={q.y.toFixed(1)}
            stroke={severityColor(tAvg)}
            strokeWidth={2}
            strokeLinecap="round"
          />
        );
      })}

      {/* Peak annotation dot + label */}
      <circle cx={peakPt.x} cy={peakPt.y} r={3.5} fill={severityColor(peakPt.t)} />
      <text
        x={peakPt.x} y={peakPt.y - 7}
        textAnchor="middle" fontSize={8} fill={severityColor(peakPt.t)}
      >
        {peakMag.toFixed(2)} G
      </text>

      {/* Y-axis ticks */}
      {yTicks.map(v => (
        <g key={v}>
          <line
            x1={PAD.left - 3} y1={yScale(v)} x2={PAD.left} y2={yScale(v)}
            stroke="rgba(255,255,255,0.2)" strokeWidth={1}
          />
          <text
            x={PAD.left - 5} y={yScale(v)}
            textAnchor="end" dominantBaseline="middle"
            fontSize={8} fill="rgba(255,255,255,0.35)"
          >
            {v}
          </text>
        </g>
      ))}

      {/* X-axis ticks (seconds) */}
      {xTicks.map((sec, i) => {
        const x = PAD.left + (tMax === 0 ? 0 : (sec / (tMax / 1000))) * plotW;
        return (
          <g key={i}>
            <line
              x1={x} y1={H - PAD.bottom} x2={x} y2={H - PAD.bottom + 3}
              stroke="rgba(255,255,255,0.2)" strokeWidth={1}
            />
            <text
              x={x} y={H - PAD.bottom + 10}
              textAnchor="middle" fontSize={8} fill="rgba(255,255,255,0.35)"
            >
              {sec.toFixed(1)}s
            </text>
          </g>
        );
      })}

      {/* Axes */}
      <line
        x1={PAD.left} y1={PAD.top} x2={PAD.left} y2={H - PAD.bottom}
        stroke="rgba(255,255,255,0.2)" strokeWidth={1}
      />
      <line
        x1={PAD.left} y1={H - PAD.bottom} x2={W - PAD.right} y2={H - PAD.bottom}
        stroke="rgba(255,255,255,0.2)" strokeWidth={1}
      />

      {/* Y-axis label */}
      <text
        x={PAD.left - 28} y={PAD.top + plotH / 2}
        textAnchor="middle" fontSize={8} fill="rgba(255,255,255,0.3)"
        transform={`rotate(-90, ${PAD.left - 28}, ${PAD.top + plotH / 2})`}
      >
        magnitude (G)
      </text>
    </svg>
  );
}


// eslint-disable-next-line @typescript-eslint/no-explicit-any
type LeafletLib = any;

/**
 * Renders a Leaflet map with the GPS track as a polyline and numbered markers.
 *
 * Leaflet is loaded from the unpkg CDN on first mount so no npm dependency is
 * needed.  The map fits its bounds to the full track automatically.  Points are
 * coloured from green (start) to red (end) to show travel direction.
 *
 * @param points - GPS samples sorted by timestamp_ms ascending (travel order).
 */
function GpsMap({ points }: { points: GpsSample[] }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef       = useRef<unknown>(null);

  useEffect(() => {
    if (points.length === 0 || !containerRef.current) return;

    // Load Leaflet CSS once
    if (!document.querySelector('link[data-leaflet]')) {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
      link.setAttribute('data-leaflet', '1');
      document.head.appendChild(link);
    }

    function initMap(L: LeafletLib) {
      if (mapRef.current || !containerRef.current) return;

      const map = L.map(containerRef.current, { zoomControl: true, attributionControl: false });
      mapRef.current = map;

      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
      }).addTo(map);

      // Draw the route polyline
      const latlngs = points.map(p => [p.latitude, p.longitude] as [number, number]);
      L.polyline(latlngs, { color: '#ff6b1a', weight: 3, opacity: 0.85 }).addTo(map);

      // Start marker (green) and end marker (red)
      const dotIcon = (color: string) =>
        L.divIcon({
          html: `<div style="width:10px;height:10px;border-radius:50%;background:${color};border:2px solid #fff;box-shadow:0 0 4px rgba(0,0,0,.6)"></div>`,
          className: '',
          iconSize: [10, 10],
          iconAnchor: [5, 5],
        });

      L.marker(latlngs[0], { icon: dotIcon('#4ade80') })
        .bindTooltip('START', { permanent: false })
        .addTo(map);

      if (latlngs.length > 1) {
        L.marker(latlngs[latlngs.length - 1], { icon: dotIcon('#e84040') })
          .bindTooltip('END', { permanent: false })
          .addTo(map);
      }

      // Add small circle markers for intermediate points (every Nth to avoid clutter)
      const step = Math.max(1, Math.floor(points.length / 40));
      for (let i = step; i < points.length - 1; i += step) {
        L.circleMarker(latlngs[i], {
          radius: 3,
          color: '#ff6b1a',
          fillColor: '#ff6b1a',
          fillOpacity: 0.6,
          weight: 1,
        }).addTo(map);
      }

      map.fitBounds(L.latLngBounds(latlngs), { padding: [16, 16] });
    }

    // Load Leaflet JS if not already present, then initialise the map
    const win = window as unknown as Record<string, unknown>;
    if (win.L) {
      initMap(win.L as LeafletLib);
    } else {
      const script = document.createElement('script');
      script.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
      script.onload = () => initMap((window as unknown as Record<string, unknown>).L as LeafletLib);
      document.head.appendChild(script);
    }

    return () => {
      // Destroy map on unmount to prevent canvas/DOM leaks
      if (mapRef.current) {
        (mapRef.current as { remove(): void }).remove();
        mapRef.current = null;
      }
    };
  }, [points]);

  if (points.length === 0) return null;

  return <div ref={containerRef} className={styles.gpsMap} />;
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

  const accelSamples = video.accelerometer?.data ?? [];
  const gpsSamples   = video.gps?.data ?? [];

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

          {/* ACCELEROMETER — time-series chart, below notes for full width */}
          {accelSamples.length > 0 ? (
            <div className={styles.accelPanel}>
              <div className={styles.panelTitle}>
                <Gauge size={13} />
                ACCELEROMETER
                <span className={styles.accelSampleCount}>
                  {video.accelerometer!.sample_count} samples
                </span>
              </div>
              <AccelerometerChart samples={accelSamples} />
            </div>
          ) : video.accelerometer ? (
            <div className={styles.accelPanel}>
              <div className={styles.panelTitle}><Gauge size={13} />ACCELEROMETER</div>
              <DataRow
                label="SAMPLES"
                value={`${video.accelerometer.sample_count} (data unavailable)`}
              />
            </div>
          ) : null}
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

          {/* GPS — route map */}
          <Panel icon={<MapPin size={13} />} title="LOCATION">
            {gpsSamples.length > 0 ? (
              <>
                <DataRow
                  label="GPS POINTS"
                  value={String(video.gps!.sample_count)}
                />
                <GpsMap points={gpsSamples} />
              </>
            ) : video.gps ? (
              /* Upload recorded in DB but file unreadable */
              <DataRow
                label="GPS POINTS"
                value={`${video.gps.sample_count} (data unavailable)`}
              />
            ) : (
              <DataRow label="GPS" value={null} />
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
