import { useEffect, useRef, useState, type ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Video,
  LogOut,
  Shield,
  ChevronDown,
  Cpu,
} from 'lucide-react';
import { useAuth0 } from '@auth0/auth0-react';

import styles from './Layout.module.css';

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth0();
  const [menuOpen, setMenuOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (!profileRef.current) {
        return;
      }
      if (!profileRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setMenuOpen(false);
      }
    }

    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleEscape);

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEscape);
    };
  }, []);

  function handleLogout() {
    logout({
      logoutParams: {
        returnTo: window.location.origin,
      },
    });
  }

  const displayName = user?.name ?? user?.nickname ?? user?.email ?? 'User';
  const userInitial = displayName.charAt(0).toUpperCase();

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

          <NavLink
              to="/devices"
              className={({ isActive }) =>
                  `${styles.link} ${isActive ? styles.linkActive : ''}`
              }
          >
            <Cpu size={16} />
            DEVICES
          </NavLink>
        </nav>

        <div className={styles.bottom}>
          <div className={styles.statusRow}>
            <Shield size={12} />
            <span className={styles.statusText}>ENCRYPTED SESSION</span>
            <span className={styles.dot} />
          </div>
        </div>
      </aside>

      <div className={styles.content}>
        <header className={styles.topbar}>
          <div />

          <div className={styles.profileArea} ref={profileRef}>
            <button
              type="button"
              className={styles.profileButton}
              onClick={() => setMenuOpen(prev => !prev)}
              aria-haspopup="menu"
              aria-expanded={menuOpen}
            >
              {user?.picture ? (
                <img
                  src={user.picture}
                  alt={displayName}
                  className={styles.avatar}
                />
              ) : (
                <div className={styles.avatarFallback}>{userInitial}</div>
              )}

              <div className={styles.profileMeta}>
                <span className={styles.profileName}>{displayName}</span>
                {user?.email && (
                  <span className={styles.profileEmail}>{user.email}</span>
                )}
              </div>

              <ChevronDown
                size={14}
                className={`${styles.chevron} ${menuOpen ? styles.chevronOpen : ''}`}
              />
            </button>

            <div
              className={`${styles.dropdown} ${menuOpen ? styles.dropdownOpen : ''}`}
              role="menu"
            >
              <button
                type="button"
                className={styles.dropdownItem}
                onClick={handleLogout}
              >
                <LogOut size={14} />
                LOGOUT
              </button>
            </div>
          </div>
        </header>

        <main className={styles.main}>{children}</main>
      </div>
    </div>
  );
}