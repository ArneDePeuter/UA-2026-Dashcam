export type Trigger = 'crash' | 'voice';

export interface Video {
    video_id: string;
    user_id: string;
    filename: string;
    recorded_at: string;
    created_at: string;
    latitude: number | null;
    longitude: number | null;
    speed_kmh: number | null;
    accel_x: number | null;
    accel_y: number | null;
    accel_z: number | null;
    trigger: Trigger;
    notes: string | null;
    duration_seconds: number | null;
    stream_url: string | null;
}

export interface VideoUpdatePayload {
    filename?: string | null;
    notes?: string | null;
}

export interface VideoListResponse {
    videos: Video[];
    total: number;
}