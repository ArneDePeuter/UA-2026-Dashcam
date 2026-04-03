import { Navigate } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';

import styles from './Home.module.css';


// ── Page ──────────────────────────────────────────────────────────────────────

/**
 * Public landing page and authentication entry point.
 *
 * Behaviour:
 * - While Auth0 is resolving the session (isLoading), a skeleton with the
 *   background grid is shown to avoid a flash of unauthenticated content.
 * - If the user is already authenticated, they are immediately redirected
 *   to /dashboard via <Navigate>.
 * - Otherwise, the login panel is shown with Sign In and Sign Up buttons.
 *   Both delegate to Auth0 Universal Login — credentials are never entered
 *   directly in this application.
 *
 * Sign Up passes `screen_hint: 'signup'` to Auth0 to pre-select the
 * registration form on the Universal Login page.
 */
export default function Home() {
  const { loginWithRedirect, isAuthenticated, isLoading, error } = useAuth0();

  if (isLoading) {
    return (
      <div className={styles.root}>
        <div className={styles.bg}>
          <div className={styles.grid} />
          <div className={styles.glow} />
        </div>

        <div className={styles.panel}>
          <div className={styles.loading}>LOADING…</div>
        </div>
      </div>
    );
  }

  if (isAuthenticated) {
    return (
      <Navigate to="/dashboard" replace />
    );
  }

  return (
    <div className={styles.root}>
      <div className={styles.bg}>
        <div className={styles.grid} />
        <div className={styles.glow} />
      </div>

      <div className={styles.panel}>

        {/* LOGO */}
        <div className={styles.logo}>
          <span className={styles.logoIcon}>⬡</span>
          <span className={styles.logoText}>DASHCAM</span>
          <span className={styles.logoSub}>SECURE PLATFORM</span>
        </div>

        {/* HERO */}
        <div className={styles.hero}>
          <h1 className={styles.title}>INCIDENT VIDEO MANAGEMENT</h1>
          <p className={styles.subtitle}>
            Securely access uploaded footage, review events, and manage protected
            dashcam records through Auth0 authentication.
          </p>
        </div>

        {/* AUTH0 ERROR */}
        {error && (
          <div className={styles.error}>
            {error.message}
          </div>
        )}

        {/* ACTIONS */}
        <div className={styles.actions}>
          <button
            type="button"
            className={styles.primaryBtn}
            onClick={() => loginWithRedirect()}
          >
            SIGN IN
          </button>

          <button
            type="button"
            className={styles.secondaryBtn}
            onClick={() =>
              loginWithRedirect({
                authorizationParams: { screen_hint: 'signup' },
              })
            }
          >
            SIGN UP
          </button>
        </div>

        <div className={styles.infoBox}>
          Authentication is handled through Auth0 Universal Login. Credentials are
          never entered directly into this application.
        </div>

        <div className={styles.footer}>Encrypted · Auth0 · OIDC · HTTPS</div>

      </div>
    </div>
  );
}
