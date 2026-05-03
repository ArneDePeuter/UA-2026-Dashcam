# Webapp

## Overview

A React single-page application that lets authenticated users view crash events recorded by their dashcam devices. It connects to the backend API using Auth0 for authentication, displays crash videos with a GPS map and accelerometer chart, and supports renaming/annotating events.

**Stack:** React 19, TypeScript, Vite, React Router v7, Auth0 React SDK, React-Leaflet, Lucide icons, CSS Modules

---

## Running

```bash
cd webapp
npm install
npm run dev       # dev server on http://localhost:5173
npm run build     # production build → dist/
```

Environment variables (`.env`):

| Variable               | Description                           |
|---|---|
| `VITE_API_BASE_URL`    | Base URL of the backend API (e.g. `http://localhost/api`) |
| `VITE_AUTH0_DOMAIN`    | Auth0 domain                          |
| `VITE_AUTH0_CLIENT_ID` | Auth0 SPA client ID                   |
| `VITE_AUTH0_AUDIENCE`  | Auth0 API audience                    |

In production the app is served by Nginx inside Docker; `nginx.conf` rewrites all paths to `index.html` for client-side routing.

---

## Project Structure

```
src/
├── App.tsx               # Route declarations
├── main.tsx              # Auth0Provider setup, React root
├── components/
│   ├── Layout.tsx        # Sidebar navigation shell
│   └── ui/
│       ├── RecordingsTable.tsx   # Crash list table
│       ├── StatCard.tsx          # Dashboard stat card
│       ├── TriggerBadge.tsx      # Colour-coded reason badge
│       └── triggerMeta.ts        # Reason → label/colour map
├── hooks/
│   ├── useApiClient.ts   # Returns a ApiClient bound to Auth0
│   └── useAsync.ts       # Generic async state machine (loading/data/error)
├── lib/
│   ├── apiClient.ts      # createApiClient(), authenticated fetch wrapper
│   └── api.ts            # Backend fetching functions: fetchVideos, fetchCrashes, etc.
├── pages/
│   ├── Home.tsx          # Landing / login page
│   ├── Dashboard.tsx     # Global stats across all devices
│   ├── Devices.tsx       # Device list + create/rename/delete
│   ├── DeviceDashboard.tsx  # Per-device stats and video list
│   ├── Videos.tsx        # All videos across all devices
│   └── VideoDetail.tsx   # Single crash, video, map, accelerometer chart
└── types/
    ├── videoTypes.ts     # CrashSummary, CrashDetail, CrashDetailFull, ...
    └── deviceTypes.ts    # Device
```

---

## Routing

| Path                         | Component          | Description                          |
|---|---|---|
| `/`                          | `Home`             | Public landing page with login button |
| `/devices`                   | `Devices`          | Device management                    |
| `/devices/:deviceId`         | `DeviceDashboard`  | Stats and recordings for one device  |
| `/dashboard`                 | `Dashboard`        | Aggregate stats across all devices   |
| `/videos`                    | `Videos`           | All crash recordings                 |
| `/videos/:deviceId/:eventId` | `VideoDetail`      | Full crash detail view               |

All routes except `/` are wrapped in `<ProtectedRoute>`, which redirects unauthenticated users back to `/` using `@auth0/auth0-react`.

---

## API Client

`src/lib/apiClient.ts` exports `createApiClient(getToken)`, a factory that returns two methods:

- **`request<T>(path, options?)`** - authenticated JSON fetch. Acquires a token via `getAccessTokenSilently`, serialises the body, and throws a descriptive error on non-2xx responses.
- **`requestBlob(path)`** - authenticated binary fetch that returns a `blob:` object URL. Used for video and thumbnail requests because `<video>` and `<img>` elements cannot attach an `Authorization` header themselves.

`src/hooks/useApiClient.ts` - client instance so it is only recreated when the Auth0 token function changes.

---

## Pages

### `Home`
Public landing page. Shows a login button uses `useAuth0().loginWithRedirect`. Redirects already-authenticated users to `/dashboard`.

### `Dashboard`
Fetches all crash summaries via `fetchCrashes` and all devices via `fetchDevices`. Displays total device count, total crash count, and crashes per device as stat cards.

### `Devices`
Full device management page. Allows creating new devices (name as input `POST /devices/`), renaming them inline, and deleting them. Shows each device's generated API key so it can be copied into the edge configuration.

### `DeviceDashboard`
Per-device view. Shows a stat card for total recordings on that device and an inline `RecordingsTable` scoped to the device via `fetchVideosForDevice`.

### `Videos`
Lists all crash recordings that have an associated video across all devices, using `fetchVideos`. Renders a `RecordingsTable` with thumbnail previews and links to the detail page.

### `VideoDetail`
The most data-rich page. Loads a `CrashDetailFull` from `GET /backend/crashes/{device_id}/{event_id}` which embeds the raw sensor arrays. Displays:

- **Video player** - `requestBlob` fetches the MP4 behind the auth layer and sets it as the `<video>` `src`.
- **Metadata panel** - event ID, reason (`TriggerBadge`), timestamp, file size, upload time.
- **GPS map** - React-Leaflet map with a `Polyline` drawn from `gps.data`, centred on the midpoint of the track.
- **Accelerometer chart** - custom SVG line chart plotting the 2-norm magnitude (‖ax, ay, az‖₂) over time. Segments are colour-interpolated from green → yellow → red based on normalised magnitude; a dashed 1 G reference line and a peak annotation are overlaid.
- **Inline editing** - name and notes fields can be edited in-place and saved via `PUT /backend/crashes/{device_id}/{event_id}`.

---

## Key Types

Defined in `src/types/videoTypes.ts`:

| Type | Matches backend schema | Used by |
|---|---|---|
| `CrashSummary` | `CrashSummaryResponse` | Dashboard, device stats |
| `CrashDetail` | `CrashDetailResponse` | Videos list, RecordingsTable |
| `CrashDetailFull` | `CrashDetailWithSensorDataResponse` | VideoDetail |
| `AccelerometerInfoWithData` | same | VideoDetail chart |
| `GpsInfoWithData` | same | VideoDetail map |
| `VideoInfo` | same | VideoDetail player |
| `VideoUpdatePayload` | `CrashUpdateRequest` | updateVideo() |

`Device` is defined in `src/types/deviceTypes.ts` and mirrors the backend `DeviceResponse`.
