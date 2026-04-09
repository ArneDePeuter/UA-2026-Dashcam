"""
Creates a device, and uploads dummy data, and tests some endpoints.
Required env vars (or edit the constants below):
    API_BASE   — e.g. http://localhost/api OR http://device:8000
    AUTH_TOKEN — valid Bearer token
"""

import io
import json
import os
import random
import sys
import httpx

# Config vars

BASE = os.getenv("API_BASE",   "http://device:8000")
TOKEN = os.getenv("AUTH_TOKEN", "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IklxaF96MTNUMUlSTlp2em9lMzgtaCJ9.eyJpc3MiOiJodHRwczovL2Rldi0xNzQ2cHp6anl1NjdyaWd5LmV1LmF1dGgwLmNvbS8iLCJzdWIiOiJPVG5SOUd4N1ZqOFpwWXVHQXFPck5sV1FaVEhOUUs4VkBjbGllbnRzIiwiYXVkIjoiaHR0cHM6Ly9hcGkuZGFzaGNhbSIsImlhdCI6MTc3NTczNjczNCwiZXhwIjoxNzc1ODIzMTM0LCJndHkiOiJjbGllbnQtY3JlZGVudGlhbHMiLCJhenAiOiJPVG5SOUd4N1ZqOFpwWXVHQXFPck5sV1FaVEhOUUs4ViJ9.W3ncqnjHreN_OolBigaXdSzxI3D5XFNN03XFUJiCqqjE6rgdnTwH4t7anAm65EEGm0in797E1ILRRmmrdTLDw4DlL0n00k_SSWtG6GVyw6pX7BcUeHg6ebtTt9ltqMzMB_YL4ihhCDWZQ4VpImjYw52T7W4uRiA52IdmESwEzCImKGbLAl70T24CMYDXGyrlmlKzy4Ns6oYZ3iXefmuI1n_zWY_TroJnixE8GRSruq9Li4ZRkW3G0NfdEkQsoKhptwMUICuF1xCklrh4KF6WZhX66TDkDPKxXPEF7jFrDFrnUKmkpHEmHVoezWcdnozHHgoJ9qSn8WE3DEpu_PxDeQ")

if not TOKEN:
    sys.exit("Set AUTH_TOKEN env var (or edit the script).")

USER_HEADERS = {"Authorization": f"Bearer {TOKEN}"}

EVENTS = [
    {"event_id": "evt-001", "reason": "hard_brake",   "timestamp_ms": 1_700_000_000_000.0},
    {"event_id": "evt-002", "reason": "sharp_corner", "timestamp_ms": 1_800_000_100_000.0},
    {"event_id": "evt-003", "reason": "animal_on_road", "timestamp_ms": 1_900_000_100_000.0},
    {"event_id": "evt-004", "reason": "sporthal_in_flightpath", "timestamp_ms": 2_600_000_100_000.0},
    {"event_id": "evt-005", "reason": "mysterious_roadbump", "timestamp_ms": 3_500_000_100_000.0},
]

# Helper funcs

def ok(label: str, r: httpx.Response) -> dict:
    if r.status_code not in (200, 201, 204):
        print(f"  FAIL  [{r.status_code}] {label}")
        print(f"        {r.text[:400]}")
        sys.exit(1)
    body = r.json() if r.content else {}
    print(f"  OK    [{r.status_code}] {label}")
    return body


def pretty(obj) -> str:
    return json.dumps(obj, indent=2, default=str)


# Create and delete devices

def create_device(client: httpx.Client) -> tuple[str, str]:
    """Creates a test device and returns (device_id, x_api_key)."""
    print("\n== Create test device =========================================")
    body = ok(
        "POST /devices",
        client.post(f"{BASE}/devices/", json={"name": "smoke-test-device"}, headers=USER_HEADERS),
    )
    device_id = body["device_id"]
    api_key = body["x_api_key"]
    print(f"        device_id : {device_id}")
    print(f"        api_key   : {api_key[:12]}…")
    return device_id, api_key


def delete_device(client: httpx.Client, device_id: str):
    print("\n== Delete test device =========================================")
    ok(
        f"DELETE /devices/{device_id}",
        client.delete(f"{BASE}/devices/{device_id}", headers=USER_HEADERS),
    )
    print(f"        device_id {device_id} removed.")


# Upload data funcs

def upload_events(client: httpx.Client, device_headers: dict):
    print("\n== Upload events ==============================================")
    for ev in EVENTS:
        body = ok(
            f"POST /backend/events  ({ev['event_id']})",
            client.post(f"{BASE}/backend/events", json=ev, headers=device_headers),
        )
        print(f"        received_at: {body.get('received_at')}")


def upload_accelerometer(client: httpx.Client, device_headers: dict):
    print("\n== Upload accelerometer =======================================")
    samples = [
        {"timestamp_ms": 1_700_000_000_000.0 + i * 10, "ax": 0.1 * i, "ay": -0.05 * i, "az": 9.8}
        for i in range(20)
    ]
    for ev in EVENTS:
        ok(
            f"POST /backend/accelerometer  ({ev['event_id']})",
            client.post(
                f"{BASE}/backend/accelerometer",
                json={"event_id": ev["event_id"], "data": samples},
                headers=device_headers,
            ),
        )


def upload_gps(client: httpx.Client, device_headers: dict):
    print("\n== Upload GPS =================================================")
    samples = [
        {"timestamp_ms": 1_700_000_000_000.0 + i * 1000,
         "longitude": 4.35 + i * 0.0001,
         "latitude":  50.85 + i * 0.0001}
        for i in range(10)
    ]
    for ev in EVENTS:
        ok(
            f"POST /backend/gps  ({ev['event_id']})",
            client.post(
                f"{BASE}/backend/gps",
                json={"event_id": ev["event_id"], "data": samples},
                headers=device_headers,
            ),
        )


def upload_video(client: httpx.Client, device_headers: dict):
    """Uploads the videos in dummy_datafiles."""
    print("\n== Upload video ===============================================")
    dirname = os.path.dirname(__file__)
    directory = os.path.join(dirname, "dummy_datafiles")
    filenames = os.listdir(directory)

    for i, ev in enumerate(EVENTS):
        i = i % len(filenames)
        with open(f"{directory}/{filenames[i]}", "rb") as fh:
            buf = io.BytesIO(fh.read())
        ok(
            f"POST /backend/video  ({ev['event_id']})",
            client.post(
                f"{BASE}/backend/video",
                data={"event_id": ev["event_id"]},
                files={"file": ("video.mp4", buf, "video/mp4")},
                headers=device_headers,
            ),
        )


# Retrieve data endpoint functions

def read_endpoints(client: httpx.Client):
    print("\n== Read: list all crashes (no video) ==========================")
    crashes = ok("GET /backend/crashes", client.get(f"{BASE}/backend/crashes", headers=USER_HEADERS))
    print(f"        {len(crashes)} crash(es) returned")
    assert len(crashes) >= 2, "Expected at least 2 crashes"
    for c in crashes[:2]:
        assert c["accelerometer"] is not None, f"Missing accelerometer for {c['event_id']}"
        assert c["gps"] is not None,           f"Missing GPS for {c['event_id']}"
        assert "video" not in c,               "Crash summary must not contain video key"

    print("\n== Read: list crashes with video ==============================")
    videos = ok("GET /backend/videos", client.get(f"{BASE}/backend/videos", headers=USER_HEADERS))
    print(f"        {len(videos)} crash(es) with video returned")
    assert len(videos) >= 1, "Expected at least 1 crash with video"
    assert videos[0]["video"] is not None, "video field must be present"
    assert any(v["event_id"] == EVENTS[0]["event_id"] for v in videos)

    print("\n== Read: single crash detail (has video) ======================")
    event_id = EVENTS[0]["event_id"]
    detail = ok(
        f"GET /backend/crashes/{event_id}",
        client.get(f"{BASE}/backend/crashes/{event_id}", headers=USER_HEADERS),
    )
    print(pretty(detail))
    assert detail["video"] is not None
    assert detail["accelerometer"] is not None
    assert detail["gps"] is not None

    print("\n== Read: single crash detail (no video) =======================")
    event_id2 = EVENTS[1]["event_id"]
    detail2 = ok(
        f"GET /backend/crashes/{event_id2}",
        client.get(f"{BASE}/backend/crashes/{event_id2}", headers=USER_HEADERS),
    )


def test_update(client: httpx.Client):
    print("\n== Update: set name and notes =================================")
    event_id = EVENTS[0]["event_id"]
    body = ok(
        f"PUT /backend/crashes/{event_id}",
        client.put(
            f"{BASE}/backend/crashes/{event_id}",
            json={"name": "highway-incident", "notes": "Sudden braking near exit 14"},
            headers=USER_HEADERS,
        ),
    )
    assert body["name"] == "highway-incident"
    assert body["notes"] == "Sudden braking near exit 14"
    print(f"        name={body['name']!r}  notes={body['notes']!r}")

    print("\n== Update: partial update (notes only) ========================")
    body2 = ok(
        f"PUT /backend/crashes/{event_id} (partial)",
        client.put(
            f"{BASE}/backend/crashes/{event_id}",
            json={"notes": "Updated notes only"},
            headers=USER_HEADERS,
        ),
    )
    assert body2["name"] == "highway-incident", "name must be unchanged after partial update"
    assert body2["notes"] == "Updated notes only"


def test_device_scoped_videos(client: httpx.Client, device_id: str):
    print("\n== Read: per-device video list ================================")
    videos = ok(
        f"GET /backend/{device_id}/videos",
        client.get(f"{BASE}/backend/{device_id}/videos", headers=USER_HEADERS),
    )
    print(f"        {len(videos)} video(s) for device {device_id}")
    assert len(videos) >= 1, "Expected at least 1 video for the test device"


## ===========================================

def test_main():
    with httpx.Client(timeout=30) as client:
        device_id, api_key = create_device(client)
        device_headers = {"x-api-key": api_key}

        try:
            upload_events(client, device_headers)
            upload_accelerometer(client, device_headers)
            upload_gps(client, device_headers)
            upload_video(client, device_headers)

            read_endpoints(client)
            test_update(client)
            test_device_scoped_videos(client, device_id)
        finally:
            # Always delete device after
            delete_device(client, device_id)

    print("\n No problems.\n")


def dummy_data_main():
    with httpx.Client(timeout=30) as client:
        device_id, api_key = create_device(client)
        device_headers = {"x-api-key": api_key}
        upload_events(client, device_headers)
        upload_accelerometer(client, device_headers)
        upload_gps(client, device_headers)
        upload_video(client, device_headers)

        read_endpoints(client)
        test_update(client)
        test_device_scoped_videos(client, device_id)

    print("\n No problems.\n")

if __name__ == "__main__":
    #test_main()
    dummy_data_main()