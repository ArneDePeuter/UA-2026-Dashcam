import type { Video, VideoListResponse } from '../types/videoTypes.ts';
import type { TokenResponse } from '../types/tokenTypes.ts';
import type { Device } from '../types/deviceTypes.ts';


const MOCK = import.meta.env.VITE_MOCK === 'true';
const BASE = '/api';

// TODO: gotta take a proper look at his, this is just a mockup

function getToken(): string | null {
  return localStorage.getItem('token');
}

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  return {
    Authorization: `Bearer ${getToken()}`,
    ...extra,
  };
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? 'Request failed');
  }
  return res.json() as Promise<T>;
}


const MOCK_TOKEN = 'mock.eyJzdWIiOiJtb2NrLXVzZXIifQ.mock';

function delay(ms = 400): Promise<void> {
  return new Promise(r => setTimeout(r, ms));
}

// In-memory list so deletes persist for the current session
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

// ── Exported functions ────────────────────────────────────────────────────────

export async function login(email: string, password: string): Promise<TokenResponse> {
  if (MOCK) {
    await delay(600);
    return { access_token: MOCK_TOKEN, token_type: 'bearer' };
  }
  const form = new URLSearchParams();
  form.append('username', email);
  form.append('password', password);
  const res = await fetch(`${BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form,
  });
  return handleResponse<TokenResponse>(res);
}

export async function register(email: string, password: string): Promise<TokenResponse> {
  if (MOCK) {
    await delay(600);
    return { access_token: MOCK_TOKEN, token_type: 'bearer' };
  }
  const res = await fetch(`${BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return handleResponse<TokenResponse>(res);
}

export async function fetchVideos(skip = 0, limit = 200): Promise<VideoListResponse> {
  if (MOCK) {
    await delay(300);
    return { videos: MOCK_VIDEOS.slice(skip, skip + limit), total: MOCK_VIDEOS.length };
  }
  const res = await fetch(`${BASE}/videos/?skip=${skip}&limit=${limit}`, {
    headers: authHeaders(),
  });
  return handleResponse<VideoListResponse>(res);
}

export async function fetchVideo(id: string): Promise<Video> {
  if (MOCK) {
    await delay(200);
    const video = MOCK_VIDEOS.find(v => v.video_id === id);
    if (!video) throw new Error(`Video ${id} not found`);
    return video;
  }
  const res = await fetch(`${BASE}/videos/${id}`, {
    headers: authHeaders(),
  });
  return handleResponse<Video>(res);
}

export async function deleteVideo(id: string): Promise<void> {
  if (MOCK) {
    await delay(200);
    const idx = MOCK_VIDEOS.findIndex(v => v.video_id === id);
    if (idx !== -1) MOCK_VIDEOS.splice(idx, 1);
    return;
  }
  const res = await fetch(`${BASE}/videos/${id}`, {
    method: 'DELETE',
    headers: authHeaders(),
  });
  await handleResponse<unknown>(res);
}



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

export async function fetchDevices(): Promise<Device[]> {
  if (MOCK) {
    await delay(300);
    return [...MOCK_DEVICES];
  }
  const res = await fetch(`${BASE}/devices/`, { headers: authHeaders() });
  return handleResponse<Device[]>(res);
}

export async function createDevice(name: string): Promise<Device> {
  if (MOCK) {
    await delay(400);
    const dev: Device = {
      device_id: `dev-${Date.now()}`,
      user_id: 'user-mock',
      name,
      x_api_key: `dsk_mock_${Math.random().toString(36).slice(2, 14)}`,
    };
    MOCK_DEVICES.push(dev);
    return dev;
  }
  const res = await fetch(`${BASE}/devices/`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ name }),
  });
  return handleResponse<Device>(res);
}

export async function updateDevice(deviceId: string, name: string): Promise<Device> {
  if (MOCK) {
    await delay(300);
    const dev = MOCK_DEVICES.find(d => d.device_id === deviceId);
    if (!dev) throw new Error('Device not found');
    dev.name = name;
    return { ...dev };
  }
  const res = await fetch(`${BASE}/devices/${deviceId}`, {
    method: 'PUT',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ name }),
  });
  return handleResponse<Device>(res);
}

export async function deleteDevice(deviceId: string): Promise<void> {
  if (MOCK) {
    await delay(300);
    const idx = MOCK_DEVICES.findIndex(d => d.device_id === deviceId);
    if (idx !== -1) MOCK_DEVICES.splice(idx, 1);
    return;
  }
  const res = await fetch(`${BASE}/devices/${deviceId}`, {
    method: 'DELETE',
    headers: authHeaders(),
  });
  await handleResponse<unknown>(res);
}




