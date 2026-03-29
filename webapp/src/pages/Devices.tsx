import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Cpu, Pencil, Trash2, ArrowRight, Copy, Check, X } from 'lucide-react';

import { fetchDevices, createDevice, updateDevice, deleteDevice } from '../lib/api';
import type { Device } from '../types/deviceTypes';
import styles from './Devices.module.css';


export default function Devices() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Add device modal
  const [addOpen, setAddOpen] = useState(false);
  const [addName, setAddName] = useState('');
  const [addLoading, setAddLoading] = useState(false);

  // Rename inline
  const [renameId, setRenameId] = useState<string | null>(null);
  const [renameName, setRenameName] = useState('');

  // Delete confirm
  const [deleteId, setDeleteId] = useState<string | null>(null);

  // Copied API key
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const navigate = useNavigate();

  useEffect(() => {
    fetchDevices()
      .then(d => { setDevices(d); setLoading(false); })
      .catch(() => { setError('Failed to load devices.'); setLoading(false); });
  }, []);

  async function handleAdd() {
    if (!addName.trim()) {
      return;
    }

    setAddLoading(true);
    try {
      const dev = await createDevice(addName.trim());
      setDevices(prev => [...prev, dev]);
      setAddName('');
      setAddOpen(false);
    } catch {
      setError('Could not add device.');
    } finally {
      setAddLoading(false);
    }
  }

  async function handleRename(deviceId: string) {
    if (!renameName.trim()) {
      return;
    }

    try {
      const updated = await updateDevice(deviceId, renameName.trim());
      setDevices(prev => prev.map(d => d.device_id === deviceId ? updated : d));
      setRenameId(null);
    } catch {
      setError('Could not rename device.');
    }
  }

  async function handleDelete(deviceId: string) {
    try {
      await deleteDevice(deviceId);
      setDevices(prev => prev.filter(d => d.device_id !== deviceId));
      setDeleteId(null);
    } catch {
      setError('Could not delete device.');
    }
  }

  function handleCopy(dev: Device) {
    navigator.clipboard.writeText(dev.x_api_key).then(() => {
      setCopiedId(dev.device_id);
      setTimeout(() => setCopiedId(null), 2000);
    });
  }

  if (loading) return <div className={styles.loading}>LOADING…</div>;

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

      {error && (
        <div className={styles.errorBanner}>
          {error}
          <button onClick={() => setError(null)}><X size={12} /></button>
        </div>
      )}

      {/* DEVICE GRID */}
      {devices.length === 0 ? (
        <div className={styles.empty}>
          <Cpu size={32} className={styles.emptyIcon} />
          <p>No devices registered yet.</p>
          <button className={styles.addBtn} onClick={() => setAddOpen(true)}>
            <Plus size={14} /> ADD YOUR FIRST DEVICE
          </button>
        </div>
      ) : (
        <div className={styles.grid}>
          {devices.map(dev => (
            <div key={dev.device_id} className={styles.card}>

              {/* Card top row */}
              <div className={styles.cardHeader}>
                <div className={styles.cardIcon}>
                  <Cpu size={18} />
                </div>

                <div className={styles.cardActions}>
                  {renameId === dev.device_id ? null : (
                    <>
                      <button
                        className={styles.iconBtn}
                        title="Rename"
                        onClick={() => { setRenameId(dev.device_id); setRenameName(dev.name); }}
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
                    </>
                  )}
                </div>
              </div>

              {/* Name / rename */}
              {renameId === dev.device_id ? (
                <div className={styles.renameRow}>
                  <input
                    className={styles.renameInput}
                    value={renameName}
                    onChange={e => setRenameName(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter') {
                        handleRename(dev.device_id);
                      }
                      if (e.key === 'Escape') {
                        setRenameId(null);
                      }
                    }}
                    autoFocus
                  />
                  <button className={styles.renameConfirm} onClick={() => handleRename(dev.device_id)}>
                    <Check size={13} />
                  </button>
                  <button className={styles.renameCancel} onClick={() => setRenameId(null)}>
                    <X size={13} />
                  </button>
                </div>
              ) : (
                <div className={styles.cardName}>{dev.name}</div>
              )}

              {/* API key row */}
              <div className={styles.apiKeyRow}>
                <span className={styles.apiKeyLabel}>API KEY</span>
                <code className={styles.apiKey}>{dev.x_api_key}</code>
                <button
                  className={styles.copyBtn}
                  title="Copy API key"
                  onClick={() => handleCopy(dev)}
                >
                  {copiedId === dev.device_id ? <Check size={12} /> : <Copy size={12} />}
                </button>
              </div>

              {/* Device ID */}
              <div className={styles.devId}>
                <span className={styles.apiKeyLabel}>ID</span>
                <code className={styles.devIdCode}>{dev.device_id}</code>
              </div>

              {/* Go to dashboard */}
              <button
                className={styles.dashBtn}
                onClick={() => navigate(`/devices/${dev.device_id}`)}
              >
                <span>OPEN DASHBOARD</span>
                <ArrowRight size={12} />
              </button>

              {/* Delete confirm overlay */}
              {deleteId === dev.device_id && (
                <div className={styles.deleteOverlay}>
                  <p>Delete <strong>{dev.name}</strong>?</p>
                  <div className={styles.deleteActions}>
                    <button className={styles.deleteConfirm} onClick={() => handleDelete(dev.device_id)}>
                      DELETE
                    </button>
                    <button className={styles.deleteCancel} onClick={() => setDeleteId(null)}>
                      CANCEL
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* ADD DEVICE MODAL */}
      {addOpen && (
        <div className={styles.modalBackdrop} onClick={() => setAddOpen(false)}>
          <div className={styles.modal} onClick={e => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <span className={styles.modalTitle}>ADD DEVICE</span>
              <button className={styles.modalClose} onClick={() => setAddOpen(false)}>
                <X size={14} />
              </button>
            </div>

            <p className={styles.modalSub}>Give your dashcam unit a recognisable name.</p>

            <input
              className={styles.modalInput}
              value={addName}
              onChange={e => setAddName(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter') {
                  handleAdd();
                }
              }}
              autoFocus
            />

            <div className={styles.modalFooter}>
              <button
                className={styles.modalSubmit}
                onClick={handleAdd}
                disabled={addLoading || !addName.trim()}
              >
                {addLoading ? 'ADDING…' : 'ADD DEVICE'}
              </button>
              <button className={styles.modalCancel} onClick={() => setAddOpen(false)}>
                CANCEL
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
