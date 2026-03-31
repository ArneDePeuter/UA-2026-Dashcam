import { type ApiClient } from './apiClient';
import type { Video, VideoListResponse } from '../types/videoTypes';
import type { Device } from '../types/deviceTypes';


// ── Mock toggle ───────────────────────────────────────────────────────────────

/**
 * When VITE_MOCK=true all functions return in-memory data without hitting
 * the network. Flip this in .env during local development.
 */
const MOCK = import.meta.env.VITE_MOCK === 'true';


// ── Mock helpers ──────────────────────────────────────────────────────────────

/** Simulates network latency in mock mode so loading states are visible. */
function delay(ms = 400): Promise<void> {
  return new Promise(r => setTimeout(r, ms));
}


// ── Mock data ─────────────────────────────────────────────────────────────────

/**
 * In-memory video list. Mutations (delete) are applied directly so they
 * persist within the current browser session during mock mode.
 */
const MOCK_VIDEOS: Video[] = [
  {
    video_id: 'vid-001',
    user_id: 'user-mock',
    filename: 'incident_2024-11-03_08-42-11.mp4',
    recorded_at: '2024-11-03T08:42:11Z',
    created_at: '2024-11-03T08:43:00Z',
    latitude: 51.0543, longitude: 3.7174,
    speed_kmh: 87, accel_x: -2.4, accel_y: 0.3, accel_z: 9.6,
    trigger: 'crash',
    notes: 'Harde rem op de E17 richting Gent. Andere wagen sneed voor.',
    duration_seconds: 45, stream_url: null,
  },
  {
    video_id: 'vid-002',
    user_id: 'user-mock',
    filename: 'voice_2024-11-05_17-15-33.mp4',
    recorded_at: '2024-11-05T17:15:33Z',
    created_at: '2024-11-05T17:16:00Z',
    latitude: 50.8503, longitude: 4.3517,
    speed_kmh: 42, accel_x: 0.1, accel_y: -0.2, accel_z: 9.8,
    trigger: 'voice', notes: null, duration_seconds: 20, stream_url: null,
  },
  {
    video_id: 'vid-003',
    user_id: 'user-mock',
    filename: 'incident_2024-11-08_13-02-55.mp4',
    recorded_at: '2024-11-08T13:02:55Z',
    created_at: '2024-11-08T13:03:30Z',
    latitude: 51.2194, longitude: 4.4025,
    speed_kmh: 112, accel_x: -5.1, accel_y: 1.2, accel_z: 8.9,
    trigger: 'crash',
    notes: 'Noodstop op de E19. Achterligger te dicht.',
    duration_seconds: 60, stream_url: null,
  },
  {
    video_id: 'vid-004',
    user_id: 'user-mock',
    filename: 'voice_2024-11-10_09-30-00.mp4',
    recorded_at: '2024-11-10T09:30:00Z',
    created_at: '2024-11-10T09:30:45Z',
    latitude: 50.9333, longitude: 5.3333,
    speed_kmh: 0, accel_x: 0.0, accel_y: 0.0, accel_z: 9.8,
    trigger: 'voice',
    notes: 'Geparkeerd — handmatig opname gestart.',
    duration_seconds: 12, stream_url: null,
  },
  {
    video_id: 'vid-005',
    user_id: 'user-mock',
    filename: 'incident_2024-11-12_21-58-44.mp4',
    recorded_at: '2024-11-12T21:58:44Z',
    created_at: '2024-11-12T21:59:10Z',
    latitude: 50.6292, longitude: 5.5797,
    speed_kmh: 98, accel_x: -3.8, accel_y: -0.9, accel_z: 9.2,
    trigger: 'crash', notes: null, duration_seconds: 30, stream_url: null,
  },
  {
    video_id: 'vid-006',
    user_id: 'user-mock',
    filename: 'voice_2024-11-15_11-11-11.mp4',
    recorded_at: '2024-11-15T11:11:11Z',
    created_at: '2024-11-15T11:11:50Z',
    latitude: 51.0, longitude: 3.5,
    speed_kmh: 65, accel_x: 0.2, accel_y: 0.1, accel_z: 9.7,
    trigger: 'voice',
    notes: 'Verdacht rijgedrag vrachtwagen opgenomen.',
    duration_seconds: 25, stream_url: null,
  },
  {
    video_id: 'vid-007',
    user_id: 'user-mock',
    filename: 'incident_2024-11-18_07-22-05.mp4',
    recorded_at: '2024-11-18T07:22:05Z',
    created_at: '2024-11-18T07:23:00Z',
    latitude: 50.7396, longitude: 3.1283,
    speed_kmh: 130, accel_x: -6.2, accel_y: 2.1, accel_z: 8.5,
    trigger: 'crash',
    notes: 'Zware botsing op R8 Kortrijk. Airbags niet geactiveerd.',
    duration_seconds: 90, stream_url: null,
  },
];

/**
 * In-memory device list. Mutations (create, rename, delete) are applied
 * directly so they persist within the current browser session during mock mode.
 */
const MOCK_DEVICES: Device[] = [
  {
    device_id: 'dev-001',
    user_id: 'user-mock',
    name: 'Tesla Model 3 – Wagen 1',
    x_api_key: 'dsk_mock_aabbccdd1111',
  },
  {
    device_id: 'dev-002',
    user_id: 'user-mock',
    name: 'Bestelwagen Depot Gent',
    x_api_key: 'dsk_mock_eeff22334455',
  },
];


// ── Video API ─────────────────────────────────────────────────────────────────

/**
 * Fetches a paginated list of recordings for the authenticated user.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param skip - Number of records to skip (for pagination). Defaults to 0.
 * @param limit - Maximum records to return. Defaults to 200.
 */
export async function fetchVideos(
  client: ApiClient,
  skip  = 0,
  limit = 200,
): Promise<VideoListResponse> {
  if (MOCK) {
    await delay(300);
    return {
      videos: MOCK_VIDEOS.slice(skip, skip + limit),
      total:  MOCK_VIDEOS.length,
    };
  }

  return client.request<VideoListResponse>(`/videos/?skip=${skip}&limit=${limit}`);
}

/**
 * Fetches a single recording by its ID.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param id - The video_id of the recording to fetch.
 * @throws When no recording with the given id exists.
 */
export async function fetchVideo(client: ApiClient, id: string): Promise<Video> {
  if (MOCK) {
    await delay(200);
    const video = MOCK_VIDEOS.find(v => v.video_id === id);
    if (!video) {
      throw new Error(`Video ${id} not found`);
    }
    return video;
  }

  return client.request<Video>(`/videos/${id}`);
}

/**
 * Permanently deletes a recording.
 *
 * @param client - Authenticated API client from createApiClient().
 * @param id - The video_id of the recording to delete.
 */
export async function deleteVideo(client: ApiClient, id: string): Promise<void> {
  if (MOCK) {
    await delay(200);
    const idx = MOCK_VIDEOS.findIndex(v => v.video_id === id);
    if (idx !== -1) {
      MOCK_VIDEOS.splice(idx, 1);
    }
    return;
  }

  await client.request<unknown>(`/videos/${id}`, { method: 'DELETE' });
}


// ── Device API ────────────────────────────────────────────────────────────────

/**
 * Fetches all devices registered to the authenticated user.
 *
 * @param client - Authenticated API client from createApiClient().
 */
export async function fetchDevices(client: ApiClient): Promise<Device[]> {
  if (MOCK) {
    await delay(300);
    return [...MOCK_DEVICES];
  }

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
  if (MOCK) {
    await delay(400);
    const dev: Device = {
      device_id: `dev-${Date.now()}`,
      user_id:   'user-mock',
      name,
      x_api_key: `dsk_mock_${Math.random().toString(36).slice(2, 14)}`,
    };
    MOCK_DEVICES.push(dev);
    return dev;
  }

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
  if (MOCK) {
    await delay(300);
    const dev = MOCK_DEVICES.find(d => d.device_id === deviceId);
    if (!dev) {
      throw new Error('Device not found');
    }
    dev.name = name;
    return { ...dev };
  }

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
  if (MOCK) {
    await delay(300);
    const idx = MOCK_DEVICES.findIndex(d => d.device_id === deviceId);
    if (idx !== -1) {
      MOCK_DEVICES.splice(idx, 1);
    }
    return;
  }

  await client.request<unknown>(`/devices/${deviceId}`, { method: 'DELETE' });
}
