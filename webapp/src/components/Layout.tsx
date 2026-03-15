import type { ReactNode } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { LayoutDashboard, Video, LogOut, Shield } from 'lucide-react';

import { useAuth } from '../hooks/useAuth';
import styles from './Layout.module.css';


export default function Layout({ children }: { children: ReactNode }) {
  const { signOut } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    signOut();
    navigate('/login');
  }

  return (
      <div className={styles.root}>
        <aside className={styles.sidebar}>
          <div className={styles.brand}>
            <span className={styles.brandIcon}>⬡</span>

            <div>
              <div className={styles.brandName}>DASHCAM</div>
              <div className={styles.brandSub}>SECURE PLATFORM</div>
            </div>
          </div>

          <nav className={styles.nav}>
            <NavLink
                to="/dashboard"
                className={({ isActive }) =>
                    `${styles.link} ${isActive ? styles.linkActive : ''}`
                }
            >
              <LayoutDashboard size={16} />
              DASHBOARD
            </NavLink>

            <NavLink
                to="/videos"
                className={({ isActive }) =>
                    `${styles.link} ${isActive ? styles.linkActive : ''}`
                }
            >
              <Video size={16} />
              RECORDINGS
            </NavLink>
          </nav>

          <div className={styles.bottom}>
            <div className={styles.statusRow}>
              <Shield size={12} />
              <span className={styles.statusText}>ENCRYPTED SESSION</span>
              <span className={styles.dot} />
            </div>

            <button className={styles.logout} onClick={handleLogout}>
              <LogOut size={14} />
              SIGN OUT
            </button>
          </div>
        </aside>

        <main className={styles.main}>
          {children}
        </main>
      </div>
  );
}
