import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  AlertTriangle,
  Mic,
  Clock,
  Camera,
  Cpu,
  Copy,
  Check,
  type LucideIcon,
} from 'lucide-react';

import { fetchDevices, fetchVideos } from '../lib/api';
import type { Device } from '../types/deviceTypes';
import type { Video, Trigger } from '../types/videoTypes';
import styles from './DeviceDashboard.module.css';


// ── Trigger badge (same pattern as Dashboard) ────────────────────────────────

interface TriggerMeta { icon: LucideIcon; label: string; color: string; }
const TRIGGER_META: Record<Trigger, TriggerMeta> = {
  crash: { icon: AlertTriangle, label: 'CRASH DETECTED', color: 'var(--red)' },
  voice: { icon: Mic,           label: 'VOICE TRIGGER',  color: 'var(--yellow)' },
};

function TriggerBadge({ trigger }: { trigger: Trigger }) {
  const { icon: Icon, label, color } = TRIGGER_META[trigger];
  return (
    <span className={styles.badge} style={{ '--c': color } as React.CSSProperties}>
      <Icon size={10} />{label}
    </span>
  );
}

// ── Component ────────────────────────────────────────────────────────────────

export default function DeviceDashboard() {
  const { deviceId } = useParams<{ deviceId: string }>();
  const navigate = useNavigate();

  const [device, setDevice] = useState<Device | null>(null);
  const [videos, setVideos] = useState<Video[]>([]);
  const [loading, setLoading] = useState(true);
  const [copiedKey, setCopiedKey] = useState(false);

  useEffect(() => {
    Promise.all([fetchDevices(), fetchVideos(0, 1000)])
      .then(([devs, vidData]) => {
        const dev = devs.find(d => d.device_id === deviceId) ?? null;
        setDevice(dev);
        // In a real API you'd filter server-side; here we do it client-side on
        // the device_id field. Mock videos don't have device_id so we show all.
        // When the real API returns device_id on videos, swap this filter in:
        // setVideos(vidData.videos.filter(v => v.device_id === deviceId));
        setVideos(vidData.videos);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [deviceId]);

  function copyKey() {
    if (!device) {
      return
    };
    navigator.clipboard.writeText(device.x_api_key).then(() => {
      setCopiedKey(true);
      setTimeout(() => setCopiedKey(false), 2000);
    });
  }

  if (loading) {
    return (
      <div className={styles.loading}>LOADING…</div>
    );
  }

  if (!device) return (
    <div className={styles.loading}>
      Device not found.{' '}
      <button className={styles.backLink} onClick={() => navigate('/devices')}>
        ← Back to devices
      </button>
    </div>
  );

  const crashCount = videos.filter(v => v.trigger === 'crash').length;
  const voiceCount = videos.filter(v => v.trigger === 'voice').length;
  const latest = videos.slice(0, 5);

  return (
    <div className={styles.root}>

      {/* BACK */}
      <button className={styles.back} onClick={() => navigate('/devices')}>
        <ArrowLeft size={13} /> DEVICES
      </button>

      {/* HEADER */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <div className={styles.deviceIcon}><Cpu size={20} /></div>
          <div>
            <h1 className={styles.title}>{device.name}</h1>
            <div className={styles.idRow}>
              <span className={styles.idLabel}>ID</span>
              <code className={styles.idCode}>{device.device_id}</code>
            </div>
          </div>
        </div>

        <div className={styles.apiKeyChip}>
          <span className={styles.apiKeyLabel}>API KEY</span>
          <code className={styles.apiKeyVal}>{device.x_api_key}</code>
          <button className={styles.copyBtn} onClick={copyKey} title="Copy API key">
            {copiedKey ? <Check size={12} /> : <Copy size={12} />}
          </button>
        </div>
      </div>

      {/* STATS */}
      <div className={styles.stats}>
        <div className={styles.statCard}>
          <div className={styles.statValue}>{videos.length}</div>
          <div className={styles.statLabel}>TOTAL RECORDINGS</div>
        </div>
        <div className={styles.statCard}>
          <div className={styles.statValue} style={{ color: 'var(--red)' }}>{crashCount}</div>
          <div className={styles.statLabel}>CRASH DETECTED</div>
        </div>
        <div className={styles.statCard}>
          <div className={styles.statValue} style={{ color: 'var(--yellow)' }}>{voiceCount}</div>
          <div className={styles.statLabel}>VOICE TRIGGERED</div>
        </div>
      </div>

      {/* RECENT RECORDINGS */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>
          <Clock size={14} />
          RECENT RECORDINGS
        </h2>

        {latest.length === 0 ? (
          <div className={styles.empty}>No recordings for this device yet.</div>
        ) : (
          <>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>TRIGGER</th>
                  <th>DATE / TIME</th>
                  <th>SPEED</th>
                  <th>FILE</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {latest.map(v => (
                  <tr
                    key={v.video_id}
                    className={styles.row}
                    onClick={() => navigate(`/videos/${v.video_id}`)}
                  >
                    <td><TriggerBadge trigger={v.trigger} /></td>

                    <td className={styles.mono}>
                      {new Date(v.recorded_at).toLocaleString()}
                    </td>

                    <td className={styles.mono}>
                      {v.speed_kmh != null
                        ? `${Math.round(v.speed_kmh)} km/h`
                        : <span className={styles.faint}>—</span>}
                    </td>

                    <td className={`${styles.mono} ${styles.filename}`}>
                      {v.filename}
                    </td>

                    <td>
                      <button className={styles.viewBtn}>
                        <span>VIEW</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {videos.length > 5 && (
              <button
                className={styles.allBtn}
                onClick={() => navigate('/videos')}
              >
                <Camera size={13} />
                <span>VIEW ALL {videos.length} RECORDINGS</span>
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
}
