/**
 * Auth0Provider is the sole authentication provider for this application.
 * It is mounted in main.tsx around the entire component tree.
 *
 * This file is kept as a named re-export so import paths inside the project
 * remain stable if the auth provider ever needs to be swapped or wrapped again.
 *
 * Consume auth state via:
 *   const { user, isAuthenticated } = useAuth0();  // identity / session info
 *   const client = useApiClient();                 // authenticated API calls
 */
export { Auth0Provider as AuthProvider } from '@auth0/auth0-react';
