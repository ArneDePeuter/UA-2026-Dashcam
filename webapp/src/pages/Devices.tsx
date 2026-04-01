import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Cpu, Pencil, Trash2, ArrowRight, Copy, Check, X } from 'lucide-react';

import { fetchDevices, createDevice, updateDevice, deleteDevice } from '../lib/api';
import { useApiClient } from '../hooks/useApiClient';
import { useAsync } from '../hooks/useAsync';
import { LoadingScreen } from '../components/ui/LoadingScreen';
import type { Device } from '../types/deviceTypes';
import styles from './Devices.module.css';


// ── ApiKeyRow ─────────────────────────────────────────────────────────────────

interface ApiKeyRowProps {
  device: Device;
  /** The device_id of the card whose key was most recently copied, or null. */
  copiedId: string | null;
  /** Called when the copy button is clicked. */
  onCopy: (dev: Device) => void;
}

/**
 * Displays a device's API key in a monospace row with a copy-to-clipboard button.
 * The button icon switches to a checkmark for 2 seconds after copying.
 */
function ApiKeyRow({ device, copiedId, onCopy }: ApiKeyRowProps) {
  return (
    <div className={styles.apiKeyRow}>
      <span className={styles.apiKeyLabel}>API KEY</span>

      <code className={styles.apiKey}>
        {device.x_api_key}
      </code>

      <button
        className={styles.copyBtn}
        title="Copy API key"
        onClick={() => onCopy(device)}
      >
        {copiedId === device.device_id
          ? <Check size={12} />
          : <Copy size={12} />
        }
      </button>
    </div>
  );
}


// ── RenameRow ─────────────────────────────────────────────────────────────────

interface RenameRowProps {
  value: string;
  onChange: (v: string) => void;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * Inline text input that replaces the device name when renaming.
 * Enter confirms, Escape cancels.
 */
function RenameRow({ value, onChange, onConfirm, onCancel }: RenameRowProps) {
  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter') {
      onConfirm();
    }

    if (e.key === 'Escape') {
      onCancel();
    }
  }

  return (
    <div className={styles.renameRow}>
      <input
        className={styles.renameInput}
        value={value}
        onChange={e => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        autoFocus
      />

      <button className={styles.renameConfirm} onClick={onConfirm}>
        <Check size={13} />
      </button>

      <button className={styles.renameCancel} onClick={onCancel}>
        <X size={13} />
      </button>
    </div>
  );
}


// ── DeleteOverlay ─────────────────────────────────────────────────────────────

interface DeleteOverlayProps {
  name: string;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * Full-card overlay that asks for delete confirmation before proceeding.
 * Rendered on top of the device card via absolute positioning.
 */
function DeleteOverlay({ name, onConfirm, onCancel }: DeleteOverlayProps) {
  return (
    <div className={styles.deleteOverlay}>
      <p>
        Delete <strong>{name}</strong>?
      </p>

      <div className={styles.deleteActions}>
        <button className={styles.deleteConfirm} onClick={onConfirm}>
          DELETE
        </button>

        <button className={styles.deleteCancel} onClick={onCancel}>
          CANCEL
        </button>
      </div>
    </div>
  );
}


// ── AddDeviceModal ────────────────────────────────────────────────────────────

interface AddDeviceModalProps {
  /** Called with the trimmed device name when the user submits. */
  onAdd: (name: string) => Promise<void>;
  /** Called when the modal is dismissed without submitting. */
  onClose: () => void;
}

/**
 * Modal dialog for registering a new device.
 * Manages its own name input and loading state so the parent page
 * doesn't need to track those details.
 * Clicking the backdrop closes the modal without saving.
 */
function AddDeviceModal({ onAdd, onClose }: AddDeviceModalProps) {
  const [name, setName]       = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit() {
    if (!name.trim()) {
      return
    }

    setLoading(true);
    await onAdd(name.trim());
    setLoading(false);
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter') {
      handleSubmit();
    }
  }

  return (
    <div className={styles.modalBackdrop} onClick={onClose}>
      <div className={styles.modal} onClick={e => e.stopPropagation()}>

        <div className={styles.modalHeader}>
          <span className={styles.modalTitle}>ADD DEVICE</span>

          <button className={styles.modalClose} onClick={onClose}>
            <X size={14} />
          </button>
        </div>

        <p className={styles.modalSub}>
          Give your dashcam unit a recognisable name.
        </p>

        <input
          className={styles.modalInput}
          value={name}
          onChange={e => setName(e.target.value)}
          onKeyDown={handleKeyDown}
          autoFocus
        />

        <div className={styles.modalFooter}>
          <button
            className={styles.modalSubmit}
            onClick={handleSubmit}
            disabled={loading || !name.trim()}
          >
            {loading ? 'ADDING…' : 'ADD DEVICE'}
          </button>

          <button className={styles.modalCancel} onClick={onClose}>
            CANCEL
          </button>
        </div>

      </div>
    </div>
  );
}


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Devices page — lists all registered dashcam units for the current user.
 *
 * Supports: adding a device (modal), renaming inline, deleting (overlay confirm),
 * copying the API key, and navigating to a device's individual dashboard.
 *
 * Mutations use a reload counter to re-fetch from the API rather than
 * patching local state manually, keeping the list in sync with the server.
 */
export default function Devices() {
  const navigate = useNavigate();
  const client   = useApiClient();

  /**
   * Incrementing counter that triggers a re-fetch via useAsync
   * whenever a device is added, renamed, or deleted.
   */
  const [reload, setReload] = useState(0);

  const { data, loading } = useAsync<Device[]>(
    () => fetchDevices(client),
    [reload],
  );

  const devices = data ?? [];

  // ── UI state ─────────────────────────────────────────────────────────────

  /** Error message shown in the banner, or null when there is no error. */
  const [error, setError] = useState<string | null>(null);

  /** Controls visibility of the Add Device modal. */
  const [addOpen, setAddOpen] = useState(false);

  /** device_id of the card currently in rename mode, or null. */
  const [renameId, setRenameId] = useState<string | null>(null);

  /** Current value of the rename input field. */
  const [renameName, setRenameName] = useState('');

  /** device_id of the card showing the delete confirmation overlay, or null. */
  const [deleteId, setDeleteId] = useState<string | null>(null);

  /** device_id whose API key was most recently copied, or null. */
  const [copiedId, setCopiedId] = useState<string | null>(null);


  // ── Mutation handlers ─────────────────────────────────────────────────────

  /** Creates a new device with the given name and re-fetches the list. */
  async function handleAdd(name: string) {
    try {
      await createDevice(client, name);
      setReload(n => n + 1);
      setAddOpen(false);
    } catch {
      setError('Could not add device.');
    }
  }

  /** Renames the given device and re-fetches the list. */
  async function handleRename(deviceId: string) {
    if (!renameName.trim()) {
      return;
    }

    try {
      await updateDevice(client, deviceId, renameName.trim());
      setReload(n => n + 1);
      setRenameId(null);
    } catch {
      setError('Could not rename device.');
    }
  }

  /** Deletes the given device and re-fetches the list. */
  async function handleDelete(deviceId: string) {
    try {
      await deleteDevice(client, deviceId);
      setReload(n => n + 1);
      setDeleteId(null);
    } catch {
      setError('Could not delete device.');
    }
  }

  /**
   * Copies the device's API key to the clipboard.
   * Sets copiedId for 2 seconds so the button shows a checkmark.
   */
  function handleCopy(dev: Device) {
    navigator.clipboard.writeText(dev.x_api_key).then(() => {
      setCopiedId(dev.device_id);
      setTimeout(() => setCopiedId(null), 2000);
    });
  }


  // ── Render ────────────────────────────────────────────────────────────────

  if (loading) {
    return (
      <LoadingScreen />
    );
  }

  return (
    <div className={styles.root}>

      {/* HEADER */}
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>DEVICES</h1>
          <p className={styles.sub}>Manage your registered dashcam units</p>
        </div>

        <button className={styles.addBtn} onClick={() => setAddOpen(true)}>
          <Plus size={14} />
          ADD DEVICE
        </button>
      </div>

      {/* ERROR BANNER */}
      {error && (
        <div className={styles.errorBanner}>
          {error}
          <button onClick={() => setError(null)}>
            <X size={12} />
          </button>
        </div>
      )}

      {/* DEVICE GRID */}
      {devices.length === 0 ? (
        <div className={styles.empty}>
          <Cpu size={32} className={styles.emptyIcon} />

          <p>No devices registered yet.</p>

          <button className={styles.addBtn} onClick={() => setAddOpen(true)}>
            <Plus size={14} />
            ADD YOUR FIRST DEVICE
          </button>
        </div>
      ) : (
        <div className={styles.grid}>
          {devices.map(dev => (
            <div key={dev.device_id} className={styles.card}>

              {/* CARD HEADER */}
              <div className={styles.cardHeader}>
                <div className={styles.cardIcon}>
                  <Cpu size={18} />
                </div>

                {renameId !== dev.device_id && (
                  <div className={styles.cardActions}>
                    <button
                      className={styles.iconBtn}
                      title="Rename"
                      onClick={() => {
                        setRenameId(dev.device_id);
                        setRenameName(dev.name);
                      }}
                    >
                      <Pencil size={13} />
                    </button>

                    <button
                      className={`${styles.iconBtn} ${styles.iconBtnDanger}`}
                      title="Delete"
                      onClick={() => setDeleteId(dev.device_id)}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                )}
              </div>

              {/* DEVICE NAME / RENAME INPUT */}
              {renameId === dev.device_id ? (
                <RenameRow
                  value={renameName}
                  onChange={setRenameName}
                  onConfirm={() => handleRename(dev.device_id)}
                  onCancel={() => setRenameId(null)}
                />
              ) : (
                <div className={styles.cardName}>
                  {dev.name}
                </div>
              )}

              {/* API KEY */}
              <ApiKeyRow
                device={dev}
                copiedId={copiedId}
                onCopy={handleCopy}
              />

              {/* DEVICE ID */}
              <div className={styles.devId}>
                <span className={styles.apiKeyLabel}>ID</span>
                <code className={styles.devIdCode}>{dev.device_id}</code>
              </div>

              {/* DASHBOARD BUTTON */}
              <button
                className={styles.dashBtn}
                onClick={() => navigate(`/devices/${dev.device_id}`)}
              >
                <span>OPEN DASHBOARD</span>
                <ArrowRight size={12} />
              </button>

              {/* DELETE CONFIRM OVERLAY */}
              {deleteId === dev.device_id && (
                <DeleteOverlay
                  name={dev.name}
                  onConfirm={() => handleDelete(dev.device_id)}
                  onCancel={() => setDeleteId(null)}
                />
              )}

            </div>
          ))}
        </div>
      )}

      {/* ADD DEVICE MODAL */}
      {addOpen && (
        <AddDeviceModal
          onAdd={handleAdd}
          onClose={() => setAddOpen(false)}
        />
      )}

    </div>
  );
}
