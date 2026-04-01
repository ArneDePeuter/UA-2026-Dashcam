import type { ReactNode } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';

import Layout from './components/Layout';
import Home from './pages/Home';
import Dashboard from './pages/Dashboard';
import Videos from './pages/Videos';
import VideoDetail from './pages/VideoDetail';
import Devices from './pages/Devices';
import DeviceDashboard from './pages/DeviceDashboard';


// ── ProtectedRoute ────────────────────────────────────────────────────────────

interface ProtectedRouteProps {
  children: ReactNode;
}

/**
 * Wraps a route element and redirects unauthenticated users to /login.
 * Shows a loading placeholder while Auth0 resolves the session.
 */
function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { isLoading, isAuthenticated } = useAuth0();

  if (isLoading) {
    return (
      <div>
        Loading...
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <Navigate to="/login" replace />
    );
  }

  return (
    <>{children}</>
  );
}


// ── App ───────────────────────────────────────────────────────────────────────

/**
 * Root component. Declares all client-side routes.
 * Protected routes are wrapped in <ProtectedRoute> and rendered inside <Layout>.
 */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={<Home />}
        />

        <Route
          path="/devices"
          element={
            <ProtectedRoute>
              <Layout>
                <Devices />
              </Layout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/devices/:deviceId"
          element={
            <ProtectedRoute>
              <Layout>
                <DeviceDashboard />
              </Layout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <Layout>
                <Dashboard />
              </Layout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/videos"
          element={
            <ProtectedRoute>
              <Layout>
                <Videos />
              </Layout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/videos/:id"
          element={
            <ProtectedRoute>
              <Layout>
                <VideoDetail />
              </Layout>
            </ProtectedRoute>
          }
        />

        {/* Catch-all: redirect unknown paths to dashboard */}
        <Route
          path="*"
          element={<Navigate to="/dashboard" replace />}
        />
      </Routes>
    </BrowserRouter>
  );
}
