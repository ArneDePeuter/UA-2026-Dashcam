import { Navigate } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import styles from './Home.module.css';

export default function Home() {
  const {
    loginWithRedirect,
    isAuthenticated,
    isLoading,
    error,
  } = useAuth0();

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
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className={styles.root}>
      <div className={styles.bg}>
        <div className={styles.grid} />
        <div className={styles.glow} />
      </div>

      <div className={styles.panel}>
        <div className={styles.logo}>
          <span className={styles.logoIcon}>⬡</span>
          <span className={styles.logoText}>DASHCAM</span>
          <span className={styles.logoSub}>SECURE PLATFORM</span>
        </div>

        <div className={styles.hero}>
          <h1 className={styles.title}>INCIDENT VIDEO MANAGEMENT</h1>
          <p className={styles.subtitle}>
            Securely access uploaded footage, review events, and manage protected
            dashcam records through Auth0 authentication.
          </p>
        </div>

        {error && <div className={styles.error}>{error.message}</div>}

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