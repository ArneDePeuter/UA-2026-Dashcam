// ── Sensor sub-objects ────────────────────────────────────────────────────────

/** A single accelerometer reading as returned by the detail endpoint. */
export interface AccelerometerSample {
    timestamp_ms: number;
    ax: number;
    ay: number;
    az: number;
}

/** A single GPS reading as returned by the detail endpoint. */
export interface GpsSample {
    timestamp_ms: number;
    longitude: number;
    latitude: number;
}

export interface AccelerometerInfo {
    id: string;
    sample_count: number;
    uploaded_at: string;
}

/**
 * AccelerometerInfo extended with the raw sample array.
 * Returned only by GET /backend/crashes/{device_id}/{event_id}.
 * ``data`` is null when the stored file cannot be read from disk.
 */
export interface AccelerometerInfoWithData extends AccelerometerInfo {
    data: AccelerometerSample[] | null;
}

export interface GpsInfo {
    id: string;
    sample_count: number;
    uploaded_at: string;
}

/**
 * GpsInfo extended with the raw GPS track points.
 * Returned only by GET /backend/crashes/{device_id}/{event_id}.
 * Points are sorted by timestamp_ms ascending (travel order).
 * ``data`` is null when the stored file cannot be read from disk.
 */
export interface GpsInfoWithData extends GpsInfo {
    data: GpsSample[] | null;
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

/**
 * Matches the backend CrashDetailWithSensorDataResponse — returned exclusively
 * by GET /backend/crashes/{device_id}/{event_id}.  The accelerometer and gps
 * fields embed the full sample arrays so the page can render charts and maps
 * without additional API calls.
 */
export interface CrashDetailFull {
    event_id: string;
    device_id: string;
    user_id: string;
    reason: string;
    timestamp_ms: number;
    received_at: string;
    name: string | null;
    notes: string | null;
    accelerometer: AccelerometerInfoWithData | null;
    gps: GpsInfoWithData | null;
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