import { type ApiClient } from './apiClient';
import type { CrashDetail, CrashDetailFull, VideoListResponse, VideoUpdatePayload } from '../types/videoTypes';
import type { Device } from '../types/deviceTypes';


// ── Video API ─────────────────────────────────────────────────────────────────

/**
 * Fetches all crashes that have an associated video, across all devices.
 * Maps to GET /backend/videos.
 *
 * Returns a VideoListResponse shape (with a synthesised `total`) so pages
 * that destructure { videos, total } continue to work unchanged.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param _skip  - Ignored (server returns all; kept for call-site compatibility).
 * @param _limit - Ignored (server returns all; kept for call-site compatibility).
 */
export async function fetchVideos(
  client: ApiClient,
  _skip  = 0,
  _limit = 200,
): Promise<VideoListResponse> {
  const videos = await client.request<CrashDetail[]>('/backend/videos');
  return { videos, total: videos.length };
}

/**
 * Fetches the full detail for a single crash event, including the raw
 * accelerometer sample array and GPS track points embedded in the response.
 * Maps to GET /backend/crashes/{device_id}/{event_id}.
 *
 * The backend returns a CrashDetailWithSensorDataResponse which extends the
 * standard detail shape with ``accelerometer.data`` and ``gps.data`` arrays.
 * Use these to render charts and maps without additional API round-trips.
 *
 * @param client   - Authenticated API client from createApiClient().
 * @param deviceId - UUID of the device that recorded the event.
 * @param eventId  - Unique event identifier assigned by the device firmware.
 * @throws When the crash does not exist or does not belong to the user.
 */
export async function fetchVideo(
  client:   ApiClient,
  deviceId: string,
  eventId:  string,
): Promise<CrashDetailFull> {
  return client.request<CrashDetailFull>(`/backend/crashes/${deviceId}/${eventId}`);
}

/**
 * There is no DELETE endpoint for crash events in the backend.
 * This stub is kept so existing call-sites compile without changes.
 *
 * @param _client   - Unused.
 * @param _deviceId - Unused.
 * @param _eventId  - Unused.
 */
export async function deleteVideo(
  _client:   ApiClient,
  _deviceId: string,
  _eventId:  string,
): Promise<void> {
  console.warn('deleteVideo: no delete endpoint on the backend — request ignored.');
}

/**
 * Updates the name and/or notes of a crash event.
 * Maps to PUT /backend/crashes/{device_id}/{event_id}.
 *
 * The backend PUT returns an EventResponse (no video field), so we re-fetch
 * the full detail afterwards so callers always receive a CrashDetailFull.
 *
 * @param client   - Authenticated API client from createApiClient().
 * @param deviceId - UUID of the device that recorded the event.
 * @param eventId  - Unique event identifier assigned by the device firmware.
 * @param payload  - Fields to update: name and/or notes.
 * @returns The updated crash detail object including sensor data arrays.
 */
export async function updateVideo(
  client:   ApiClient,
  deviceId: string,
  eventId:  string,
  payload:  VideoUpdatePayload,
): Promise<CrashDetailFull> {
  await client.request<unknown>(`/backend/crashes/${deviceId}/${eventId}`, {
    method: 'PUT',
    body:   payload,
  });
  return fetchVideo(client, deviceId, eventId);
}

/**
 * Fetches all crashes with a video for a single device.
 * Maps to GET /backend/{device_id}/videos.
 *
 * @param client   - Authenticated API client from createApiClient().
 * @param deviceId - UUID of the device to scope the fetch to.
 */
export async function fetchVideosForDevice(
  client:   ApiClient,
  deviceId: string,
): Promise<VideoListResponse> {
  const videos = await client.request<CrashDetail[]>(`/backend/${deviceId}/videos`);
  return { videos, total: videos.length };
}

/**
 * Fetches all crash summaries (with or without video) across all devices.
 * Maps to GET /backend/crashes.
 *
 * Used by Dashboard to get a total incident count that includes events
 * which have no video upload yet.
 *
 * @param client - Authenticated API client from createApiClient().
 */
export async function fetchCrashes(client: ApiClient): Promise<CrashDetail[]> {
  return client.request<CrashDetail[]>('/backend/crashes');
}

/**
 * Returns the React Router path for a crash detail page.
 * Mirrors the backend URL structure so the frontend path is self-documenting.
 *
 * @example
 * navigate(videoPath(v.device_id, v.event_id));
 * // → /videos/550e8400-e29b-41d4-a716-446655440000/evt-abc123
 */
export function videoPath(deviceId: string, eventId: string): string {
  return `/videos/${deviceId}/${eventId}`;
}


// ── Device API ────────────────────────────────────────────────────────────────

/**
 * Fetches all devices registered to the authenticated user.
 *
 * @param client - Authenticated API client from createApiClient().
 */
export async function fetchDevices(client: ApiClient): Promise<Device[]> {
  return client.request<Device[]>('/devices/');
}

/**
 * Registers a new device under the authenticated user's account.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param name - Human-readable name for the device (e.g. "Tesla Model 3").
 * @returns The newly created device including its generated API key.
 */
export async function createDevice(client: ApiClient, name: string): Promise<Device> {
  return client.request<Device>('/devices/', {
    method: 'POST',
    body:   { name },
  });
}

/**
 * Renames an existing device.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param deviceId - The device_id of the device to update.
 * @param name - The new display name.
 * @returns The updated device object.
 */
export async function updateDevice(
  client:   ApiClient,
  deviceId: string,
  name:     string,
): Promise<Device> {
  return client.request<Device>(`/devices/${deviceId}`, {
    method: 'PUT',
    body:   { name },
  });
}

/**
 * Permanently deletes a device and its associated API key.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param deviceId - The device_id of the device to delete.
 */
export async function deleteDevice(client: ApiClient, deviceId: string): Promise<void> {
  await client.request<unknown>(`/devices/${deviceId}`, { method: 'DELETE' });
}
