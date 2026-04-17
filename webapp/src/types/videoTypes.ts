// ── Sensor sub-objects ────────────────────────────────────────────────────────

export interface AccelerometerInfo {
    id: string;
    sample_count: number;
    uploaded_at: string;
}

export interface GpsInfo {
    id: string;
    sample_count: number;
    uploaded_at: string;
}

export interface VideoInfo {
    id: string;
    file_size_bytes: number;
    uploaded_at: string;
    video_url: string;
    thumbnail_url: string | null;
}

// ── Crash / event shapes ──────────────────────────────────────────────────────

/**
 * Matches the backend CrashSummaryResponse — returned by list-all-crashes
 * endpoints (no video payload).
 */
export interface CrashSummary {
    event_id: string;
    device_id: string;
    user_id: string;
    reason: string;
    timestamp_ms: number;
    received_at: string;
    name: string | null;
    notes: string | null;
    accelerometer: AccelerometerInfo | null;
    gps: GpsInfo | null;
}

/**
 * Matches the backend CrashDetailResponse — returned by single-crash and
 * list-videos endpoints (includes video payload).
 */
export interface CrashDetail extends CrashSummary {
    video: VideoInfo | null;
}

export interface VideoListResponse {
    videos: CrashDetail[];
    total: number;
}
// ── Update payload ────────────────────────────────────────────────────────────

export interface VideoUpdatePayload {
    name?: string | null;
    notes?: string | null;
}