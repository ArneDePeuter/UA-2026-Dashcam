import {useState, type SyntheticEvent} from 'react';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../hooks/useAuth';
import { login, register } from '../lib/api';
import styles from './Login.module.css';


type Mode = 'login' | 'register';

export default function Login() {
  // Login or register mode
  const [mode, setMode] = useState<Mode>('login');
  // Fields
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  // Error/progressing
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  // Hooks
  const { signIn } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: SyntheticEvent<HTMLFormElement>) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      // Decide function base on mode and execute, then sign in and navigate to dashboard
      const fn = mode === 'login' ? login : register;
      const data = await fn(email, password);
      signIn(data.access_token);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong');
    } finally {
      setLoading(false);
    }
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

          <div className={styles.tabs}>
            <button
                className={`${styles.tab} ${mode === 'login' ? styles.tabActive : ''}`}
                onClick={() => setMode('login')}
            >
              LOGIN
            </button>
            <button
                className={`${styles.tab} ${mode === 'register' ? styles.tabActive : ''}`}
                onClick={() => setMode('register')}
            >
              REGISTER
            </button>
          </div>

          <form className={styles.form} onSubmit={handleSubmit}>
            <label className={styles.field}>
              <span className={styles.label}>EMAIL</span>
              <input
                  className={styles.input}
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="admin@gmail.com"
                  required
              />
            </label>

            <label className={styles.field}>
              <span className={styles.label}>PASSWORD</span>
              <input
                  className={styles.input}
                  type="password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
              />
            </label>

            {error && <div className={styles.error}> {error} </div>}

            <button className={styles.submit} type="submit" disabled={loading}>
              {loading ? 'AUTHENTICATING…' : mode === 'login' ? 'ACCESS PLATFORM' : 'CREATE ACCOUNT'}
            </button>
          </form>

          <div className={styles.footer}>Encrypted · JWT · bcrypt · HTTPS</div>
        </div>
      </div>
  );
}
