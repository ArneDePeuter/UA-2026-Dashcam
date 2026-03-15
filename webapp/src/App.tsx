import type { ReactNode } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

import { useAuth } from './hooks/useAuth';
import Layout from './components/Layout';
import { AuthProvider } from "./components/AuthProvider.tsx";
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Videos from './pages/Videos';
import VideoDetail from './pages/VideoDetail';


function ProtectedRoute({ children } : { children: ReactNode }) {
  const { isAuthed } = useAuth();
  if (!isAuthed) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

function PublicRoute({ children }: { children: ReactNode }) {
  const { isAuthed } = useAuth();
  if (isAuthed) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}


export default function App() {
  return (
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route
                path="/login"
                element={
                  <PublicRoute>
                    <Login />
                  </PublicRoute>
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

            <Route
                path="*"
                element={<Navigate to="/dashboard" replace />}
            />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
  );
}