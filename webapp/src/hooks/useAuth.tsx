import { useAuth0 } from '@auth0/auth0-react';


/**
 * Thin convenience wrapper around useAuth0().
 *
 * Exposes only the subset of Auth0 state the rest of the app actually uses,
 * so components stay decoupled from the Auth0 API surface.
 *
 * For authenticated API calls use useApiClient() instead.
 *
 * @returns isAuthenticated, isLoading, user, and logout from Auth0.
 */
export function useAuth() {
  const { isAuthenticated, isLoading, user, logout } = useAuth0();

  return { isAuthenticated, isLoading, user, logout };
}
