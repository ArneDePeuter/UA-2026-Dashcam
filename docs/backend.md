# Backend

## Overview

The backend is a single FastAPI service that handles device management, crash event uploading, and data serving for the webapp. It is deployed as a Docker container behind Traefik, which strips the `/api` prefix before forwarding requests.

**Stack:** Python 3.11, FastAPI, SQLAlchemy (async), PostgreSQL, Auth0 (RS256 JWT)

---

## Running

The service is started via the root `docker-compose.yml`:

```bash
docker compose up device
```

Required environment variables (set in `.env`):

| Variable       | Description                          |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (asyncpg) |
| `ROOT_PATH`    | FastAPI root path prefix (`/api`)    |
| `DOMAIN`       | Auth0 domain URL                     |
| `AUDIENCE`     | Auth0 API audience                   |

---

## Authentication

### Webapp

Every webapp-facing endpoint requires a valid **Auth0 Bearer JWT** in the `Authorization` header. The service fetches the JWKS from `{DOMAIN}/.well-known/jwks.json` (cached for 1 hour) and validates the RS256 signature, issuer, and audience on every request.

### Devices

Edge devices authenticate with an **`X-Api-Key` header**. The key is looked up in the `devices` table; a 401 is returned if it is missing or unknown.

---

## Data Model

### `devices`

| Column       | Type   | Description                          |
|---|---|---|
| `device_id`  | UUID   | Primary key                          |
| `user_id`    | String | Auth0 subject of the owning user     |
| `name`       | String | Human-readable display name          |
| `x_api_key`  | String | Unique API key issued to the device  |

### `events`

| Column         | Type     | Description                                    |
|---|---|---|
| `id`           | UUID     | Surrogate primary key                          |
| `event_id`     | String   | ID assigned by the device (e.g. `coral-ml-…`) |
| `device_id`    | UUID     | FK → devices                                   |
| `user_id`      | String   | Denormalised for fast per-user queries         |
| `reason`       | String   | Detection trigger (e.g. `accelerometer_threshold`) |
| `timestamp_ms` | Float    | Unix timestamp in milliseconds                 |
| `received_at`  | DateTime | Server time of receipt                         |
| `name`         | String?  | User-editable label                            |
| `notes`        | Text?    | User-editable notes                            |

`(event_id, device_id)` has a unique constraint so the edge can safely re-send the same event without creating duplicates.

### `video_uploads`

Stores the path and size of each uploaded MP4, plus an optional thumbnail path (JPEG extracted from the first keyframe on upload).

### `accelerometer_uploads` / `gps_uploads`

Metadata records pointing to JSON files on disk. The actual sample arrays are not stored in the database.

---

## File Storage

Files are written under `$STORAGE_DIR/<device_id>/<event_id>/`:

| File                  | Content                              |
|---|---|
| `video.mp4`           | Raw MP4 clip                         |
| `thumbnail.jpg`       | First keyframe, JPEG quality 80      |
| `accelerometer.json`  | Array of `{timestamp_ms, ax, ay, az}` |
| `gps.json`            | Array of `{timestamp_ms, latitude, longitude}` |

The storage module (`app/storage.py`) exposes async helpers (`save_video`, `save_accelerometer`, `save_gps`, `save_thumbnail`, `load_accelerometer`, `load_gps`) that offload blocking I/O to a thread pool via `asyncio.to_thread`.

---

## API Reference

Interactive docs are available at `http://localhost/api/docs` when running locally.

### Health

| Method | Path      | Auth | Description         |
|---|---|---|---|
| `GET`  | `/health` | None | Returns `{"status":"ok"}` |

### Devices (`/devices/`)

All device endpoints require a valid Auth0 Bearer token.

| Method   | Path                    | Description                             |
|---|---|---|
| `POST`   | `/devices/`             | Register a new device; returns its generated API key |
| `GET`    | `/devices/`             | List all devices for the authenticated user |
| `PUT`    | `/devices/{device_id}`  | Rename a device                      |
| `DELETE` | `/devices/{device_id}`  | Delete a device                      |
| `GET`    | `/devices/resolve`      | Validate an `X-Api-Key` header; returns `{device_id, user_id}` — used internally by the edge uploader |

### Backend (device-facing) (`/backend/`)

All backend endpoints require an `X-Api-Key` header.

| Method | Path                      | Description                                   |
|---|---|---|
| `POST` | `/backend/events`         | Upsert a crash event (idempotent on `event_id + device_id`) |
| `POST` | `/backend/video`          | Upload MP4 as `multipart/form-data`; max 500 MB |
| `POST` | `/backend/accelerometer`  | Upload accelerometer window as JSON           |
| `POST` | `/backend/gps`            | Upload GPS window as JSON                     |

### Backend (webapp-facing) (`/backend/`)

All endpoints require a valid Auth0 Bearer token.

| Method | Path                                              | Description |
|---|---|---|
| `GET`  | `/backend/crashes`                                | All crash summaries for the user (no video) |
| `GET`  | `/backend/videos`                                 | All crashes that have a video, across all devices |
| `GET`  | `/backend/crashes/{device_id}/{event_id}`         | Full detail for one crash including raw sensor arrays |
| `GET`  | `/backend/crashes/{device_id}/{event_id}/video`   | Stream the MP4 file |
| `GET`  | `/backend/crashes/{device_id}/{event_id}/thumbnail` | JPEG thumbnail |
| `PUT`  | `/backend/crashes/{device_id}/{event_id}`         | Update `name` and/or `notes` |
| `GET`  | `/backend/{device_id}/videos`                     | All crashes with a video scoped to one device |

#### Response shapes

**`CrashSummaryResponse`** — returned by `GET /backend/crashes`:
```json
{
  "event_id": "coral-ml-1712345678000",
  "device_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "auth0|abc",
  "reason": "crash",
  "timestamp_ms": 1712345678000,
  "received_at": "2024-04-05T14:00:00",
  "name": null,
  "notes": null,
  "accelerometer": { "id": "…", "sample_count": 75, "uploaded_at": "…" },
  "gps": { "id": "…", "sample_count": 15, "uploaded_at": "…" }
}
```

**`CrashDetailWithSensorDataResponse`** — returned by `GET /backend/crashes/{device_id}/{event_id}`: same as above, plus:
```json
{
  "accelerometer": {
    "id": "…", "sample_count": 75, "uploaded_at": "…",
    "data": [{ "timestamp_ms": 0, "ax": 0.01, "ay": -0.02, "az": 1.0 }, "…"]
  },
  "gps": {
    "id": "…", "sample_count": 15, "uploaded_at": "…",
    "data": [{ "timestamp_ms": 0, "latitude": 51.05, "longitude": 4.72 }, "…"]
  },
  "video": {
    "id": "…", "file_size_bytes": 4200000, "uploaded_at": "…",
    "video_url": "http://…/backend/crashes/…/video",
    "thumbnail_url": "http://…/backend/crashes/…/thumbnail"
  }
}
```

`accelerometer.data` and `gps.data` are `null` when the file is missing from disk.
