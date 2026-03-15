import type { Video, VideoListResponse } from '../types/videoTypes.ts';
import type { TokenResponse } from '../types/tokenTypes.ts';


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

export async function login(email: string, password: string): Promise<TokenResponse> {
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
  const res = await fetch(`${BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return handleResponse<TokenResponse>(res);
}

export async function fetchVideos(skip = 0, limit = 200): Promise<VideoListResponse> {
  const res = await fetch(`${BASE}/videos/?skip=${skip}&limit=${limit}`, {
    headers: authHeaders(),
  });
  return handleResponse<VideoListResponse>(res);
}

export async function fetchVideo(id: string): Promise<Video> {
  const res = await fetch(`${BASE}/videos/${id}`, {
    headers: authHeaders(),
  });
  return handleResponse<Video>(res);
}

export async function deleteVideo(id: string): Promise<void> {
  const res = await fetch(`${BASE}/videos/${id}`, {
    method: 'DELETE',
    headers: authHeaders(),
  });
  await handleResponse<unknown>(res);
}

