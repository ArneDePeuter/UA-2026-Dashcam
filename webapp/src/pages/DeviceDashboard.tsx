import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Clock, Cpu, Copy, Check } from 'lucide-react';

import { fetchDevices, fetchVideos } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { StatCard } from '../components/ui/StatCard';
import { RecordingsTable } from '../components/ui/RecordingsTable';
import { LoadingScreen } from '../components/ui/LoadingScreen';
import type { Device } from '../types/deviceTypes';
import type { Video } from '../types/videoTypes';
import styles from './DeviceDashboard.module.css';


// ── Constants ─────────────────────────────────────────────────────────────────

/** Number of recent recordings shown in the preview table. */
const RECENT_LIMIT = 5;

/**
 * Upper bound for the video fetch used on this page.
 * In a real API this would be filtered server-side by device_id instead.
 */
const VIDEO_FETCH_LIMIT = 1000;


// ── Helpers ───────────────────────────────────────────────────────────────────

/**
 * Finds a device by id in the given list.
 * Returns null when no match is found, rather than throwing.
 */
function findDevice(devices: Device[], id: string | undefined): Device | null {
  return devices.find(d => d.device_id === id) ?? null;
}


// ── ApiKeyChip ────────────────────────────────────────────────────────────────

interface ApiKeyChipProps {
  apiKey: string;
}

/**
 * Compact chip that displays an API key with a copy-to-clipboard button.
 * Manages its own copied state — the icon switches to a checkmark for 2 seconds.
 * Used in the page header so it doesn't clutter the parent component's state.
 */
function ApiKeyChip({ apiKey }: ApiKeyChipProps) {
  const [copied, setCopied] = useState(false);

  function handleCopy() {
    navigator.clipboard.writeText(apiKey).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  return (
    <div className={styles.apiKeyChip}>
      <span className={styles.apiKeyLabel}>API KEY</span>

      <code className={styles.apiKeyVal}>{apiKey}</code>

      <button className={styles.copyBtn} onClick={handleCopy} title="Copy API key">
        {copied
          ? <Check size={12} />
          : <Copy size={12} />
        }
      </button>
    </div>
  );
}


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Device dashboard page — shows stats and recent recordings for a single device.
 *
 * Fetches both the device list and all videos in parallel.
 * The device is looked up client-side from the list by the :deviceId URL param.
 *
 * NOTE: Mock videos don't carry a device_id field, so all videos are shown.
 * When the real API returns device_id on videos, replace the client-side
 * approach with a server-side filter: fetchVideos(client, 0, limit, { deviceId }).
 */
export default function DeviceDashboard() {
  const { deviceId } = useParams<{ deviceId: string }>();
  const navigate     = useNavigate();
  const client       = useApiClient();

  const { data, loading } = useAsync(
    () => Promise.all([
      fetchDevices(client),
      fetchVideos(client, 0, VIDEO_FETCH_LIMIT),
    ]),
    [deviceId],
  );

  if (loading) {
    return (
      <LoadingScreen />
    );
  }

  const [devices, videoData] = data ?? [[], { videos: [], total: 0 }];
  const device = findDevice(devices, deviceId);

  if (!device) {
    return (
      <LoadingScreen message="Device not found." />
    );
  }

  // TODO: filter server-side once the API exposes device_id on Video.
  const videos: Video[]  = videoData.videos;
  const crashCount       = videos.filter(v => v.trigger === 'crash').length;
  const voiceCount       = videos.filter(v => v.trigger === 'voice').length;

  return (
    <div className={styles.root}>

      {/* BACK */}
      <button className={styles.back} onClick={() => navigate('/devices')}>
        <ArrowLeft size={13} />
        DEVICES
      </button>

      {/* HEADER */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <div className={styles.deviceIcon}>
            <Cpu size={20} />
          </div>

          <div>
            <h1 className={styles.title}>{device.name}</h1>

            <div className={styles.idRow}>
              <span className={styles.idLabel}>ID</span>
              <code className={styles.idCode}>{device.device_id}</code>
            </div>
          </div>
        </div>

        <ApiKeyChip apiKey={device.x_api_key} />
      </div>

      {/* STATS */}
      <div className={styles.stats}>
        <StatCard label="TOTAL RECORDINGS" value={videos.length} />
        <StatCard label="CRASH DETECTED"   value={crashCount} valueColor="var(--red)" />
        <StatCard label="VOICE TRIGGERED"  value={voiceCount} valueColor="var(--yellow)" />
      </div>

      {/* RECENT RECORDINGS */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>
          <Clock size={14} />
          RECENT RECORDINGS
        </h2>

        {videos.length === 0 ? (
          <div className={styles.empty}>
            No recordings for this device yet.
          </div>
        ) : (
          <RecordingsTable
            videos={videos}
            limit={RECENT_LIMIT}
            total={videos.length}
            onViewAll={() => navigate('/videos')}
          />
        )}
      </div>

    </div>
  );
}
