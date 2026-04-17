import { type GetTokenSilentlyOptions } from '@auth0/auth0-react';


// ── Types ─────────────────────────────────────────────────────────────────────

/**
 * Function signature that matches Auth0's getAccessTokenSilently.
 * Typed explicitly so apiClient stays decoupled from the Auth0 React hook
 * and can be tested or replaced independently.
 */
type GetToken = (options?: GetTokenSilentlyOptions) => Promise<string>;

/** Subset of fetch's RequestInit that apiClient builds upon. */
interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  /** Extra headers merged on top of Authorization and Content-Type. */
  headers?: Record<string, string>;
}


// ── Constants ─────────────────────────────────────────────────────────────────

const BASE_URL = import.meta.env.VITE_API_BASE_URL as string;


// ── Internal helpers ──────────────────────────────────────────────────────────

/**
 * Parses the response body and throws a descriptive error for non-2xx statuses.
 * Tries to read `detail` from the JSON body (FastAPI convention),
 * falls back to the HTTP status text when the body is not JSON.
 * Returns undefined for 204 No Content responses (e.g. DELETE endpoints).
 */
async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? 'Request failed');
  }

  if (res.status === 204 || res.headers.get('content-length') === '0') {
    return undefined as T;
  }

  return await res.json() as Promise<T>;
}


// ── Public API ────────────────────────────────────────────────────────────────

/**
 * Creates a typed API client bound to Auth0's getAccessTokenSilently.
 *
 * Call this once per component (or hook) by passing in the function from
 * useAuth0(). The returned `request` function handles token acquisition,
 * header construction, and response parsing for every API call.
 *
 * @example
 * const { getAccessTokenSilently } = useAuth0();
 * const client = createApiClient(getAccessTokenSilently);
 *
 * const videos = await client.request<VideoListResponse>('/videos/');
 * const device = await client.request<Device>('/devices/', {
 *   method: 'POST',
 *   body: { name: 'My dashcam' },
 * });
 */
export function createApiClient(getToken: GetToken) {
  /**
   * Executes an authenticated fetch request against the API.
   *
   * Automatically:
   * - Fetches a fresh Auth0 access token via getAccessTokenSilently.
   * - Sets the Authorization header.
   * - Serialises the body to JSON and sets Content-Type when a body is provided.
   * - Parses the response and throws on non-2xx statuses.
   *
   * @param path - API path relative to BASE_URL (e.g. "/videos/").
   * @param options - Optional method, body, and extra headers.
   * @returns The parsed JSON response body typed as T.
   */
  async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const accessToken = await getToken();

    const headers: Record<string, string> = {
      Authorization: `Bearer ${accessToken}`,
      ...options.headers,
    };

    if (options.body !== undefined) {
      headers['Content-Type'] = 'application/json';
    }

    const res = await fetch(`${BASE_URL}${path}`, {
      method:  options.method ?? 'GET',
      headers,
      body:    options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });

    return handleResponse<T>(res);
  }

  /**
   * Executes an authenticated fetch and returns a local object URL for the
   * binary response body (e.g. video or image files).
   *
   * Use this instead of passing the raw API URL to <video> or <img> — those
   * elements cannot attach an Authorization header, so they would receive a 401.
   * The caller is responsible for revoking the URL via URL.revokeObjectURL()
   * when it is no longer needed to avoid memory leaks.
   *
   * @param path - API path relative to BASE_URL.
   * @returns A blob: object URL that can be used as a src attribute.
   */
  async function requestBlob(path: string): Promise<string> {
    const accessToken = await getToken();

    const res = await fetch(`${BASE_URL}${path}`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail ?? 'Request failed');
    }

    const blob = await res.blob();
    return URL.createObjectURL(blob);
  }

  return { request, requestBlob };
}

/** Type of the client returned by createApiClient, for use in prop/parameter types. */
export type ApiClient = ReturnType<typeof createApiClient>;