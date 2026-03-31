import { useAuth0 } from '@auth0/auth0-react';

import { createApiClient, type ApiClient } from '../lib/apiClient';


/**
 * Returns an authenticated API client for the current user.
 *
 * Wraps createApiClient with Auth0's getAccessTokenSilently so components
 * don't need to import useAuth0 themselves — they just call useApiClient()
 * and pass the result straight into any api.ts function.
 *
 * The client object is recreated on every render (stable because
 * getAccessTokenSilently is stable across renders from Auth0), but since
 * it holds no state this has no meaningful cost.
 *
 * @example
 * const client = useApiClient();
 * const { data } = useAsync(() => fetchVideos(client), []);
 */
export function useApiClient(): ApiClient {
  const { getAccessTokenSilently } = useAuth0();

  return createApiClient(getAccessTokenSilently);
}
