"""
test_backend.py — integration tests + dummy-data seeder.

Usage
-----
Run tests only (creates then deletes a throwaway device):
    python test_backend.py --test

Seed dummy data only (creates a device and leaves it, for local dev):
    python test_backend.py --seed

Run both (default):
    python test_backend.py

Required env vars:
    API_BASE    — e.g. http://localhost/api  (default: http://device:8000)
    AUTH_TOKEN  — valid Bearer token
"""

import io
import json
import math
import os
import random
import sys
import httpx

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

BASE  = os.getenv("API_BASE",    "http://device:8000")
TOKEN = os.getenv("AUTH_TOKEN",  "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IklxaF96MTNUMUlSTlp2em9lMzgtaCJ9.eyJpc3MiOiJodHRwczovL2Rldi0xNzQ2cHp6anl1NjdyaWd5LmV1LmF1dGgwLmNvbS8iLCJzdWIiOiJPVG5SOUd4N1ZqOFpwWXVHQXFPck5sV1FaVEhOUUs4VkBjbGllbnRzIiwiYXVkIjoiaHR0cHM6Ly9hcGkuZGFzaGNhbSIsImlhdCI6MTc3NTkwMjczMiwiZXhwIjoxNzc1OTg5MTMyLCJndHkiOiJjbGllbnQtY3JlZGVudGlhbHMiLCJhenAiOiJPVG5SOUd4N1ZqOFpwWXVHQXFPck5sV1FaVEhOUUs4ViJ9.nfrN7aVyXrXSjUkJzCQy37ulK1yNC3-OB6fBijyXwMphYSNPCn9UKD5WeY1qr-jWhr960lbRF-uGAr_0FNOpliqhofnmUIDgXcDzY4aZ-681QhL4NNs_f9Q7QYRqt2hgCY2_UsMhNG802oDd_OlPfs8JzjUcUFU7obrkTW4f0e2EyaNhF_o74Wg5oYLhN0vh_0MrKtawiyhaHzRhtZV7ot1braF_5yUl7qiQdm5WfqLmk507dfxQgA48nWS66oCUXHnqEytiRGiDK66ZEqK1mtEbGCqDWekOlm986EOhKjT_AJGuccqfFZW0pMadPt3TTWPiBQHadFTIlN2Y6fMDWw")

if not TOKEN:
    sys.exit("Set AUTH_TOKEN env var.")

USER_HEADERS = {"Authorization": f"Bearer {TOKEN}"}

REASONS = [
    "hard_brake", "sharp_corner", "animal_on_road",
    "sporthal_in_flightpath", "mysterious_roadbump",
]

# Events used for the test run (cleaned up afterwards)
TEST_EVENTS = [
    {"event_id": f"test-evt-{i:03d}", "reason": REASONS[i % len(REASONS)],
     "timestamp_ms": 1_700_000_000_000.0 + i * 3_600_000}
    for i in range(5)
]

# Events seeded as dummy data (not cleaned up)
SEED_EVENTS = [
    {"event_id": f"seed-evt-{i:03d}", "reason": REASONS[i % len(REASONS)],
     "timestamp_ms": 1_750_000_000_000.0 + i * 7_200_000}
    for i in range(8)
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ok(label: str, r: httpx.Response) -> dict:
    if r.status_code not in (200, 201, 204):
        print(f"  FAIL  [{r.status_code}] {label}")
        print(f"        {r.text[:500]}")
        sys.exit(1)
    body = r.json() if r.content and r.status_code != 204 else {}
    print(f"  OK    [{r.status_code}] {label}")
    return body


def pretty(obj) -> str:
    return json.dumps(obj, indent=2, default=str)


def _rand_accel_samples(event_ts: float, n: int = 50) -> list[dict]:
    """Generate n accelerometer samples with a simulated bump at the midpoint."""
    samples = []
    for i in range(n):
        t = event_ts + i * 10
        # Spike in the Z axis at the midpoint to simulate an impact
        az = 9.81 + (15.0 * math.exp(-((i - n // 2) ** 2) / 20.0))
        samples.append({
            "timestamp_ms": t,
            "ax": round(random.gauss(0.0, 0.3), 4),
            "ay": round(random.gauss(0.0, 0.3), 4),
            "az": round(az, 4),
        })
    return samples


def _rand_gps_samples(event_ts: float, n: int = 20) -> list[dict]:
    """Generate n GPS samples as a random walk starting near Brussels."""
    lat, lon = 50.8503 + random.uniform(-0.05, 0.05), 4.3517 + random.uniform(-0.05, 0.05)
    samples = []
    for i in range(n):
        lat += random.gauss(0, 0.0001)
        lon += random.gauss(0, 0.0001)
        samples.append({
            "timestamp_ms": event_ts + i * 1000,
            "latitude":  round(max(-90,  min(90,  lat)), 6),
            "longitude": round(max(-180, min(180, lon)), 6),
        })
    return samples


# ---------------------------------------------------------------------------
# Upload helpers
# ---------------------------------------------------------------------------

def create_device(client: httpx.Client, name: str = "test-device") -> tuple[str, str]:
    print(f"\n== Create device: {name} =====================================")
    body = ok(
        "POST /devices/",
        client.post(f"{BASE}/devices/", json={"name": name}, headers=USER_HEADERS),
    )
    print(f"        device_id : {body['device_id']}")
    print(f"        api_key   : {body['x_api_key'][:12]}…")
    return body["device_id"], body["x_api_key"]


def delete_device(client: httpx.Client, device_id: str):
    print(f"\n== Delete device {device_id} ==================================")
    ok(f"DELETE /devices/{device_id}", client.delete(f"{BASE}/devices/{device_id}", headers=USER_HEADERS))


def upload_events(client: httpx.Client, device_headers: dict, events: list[dict]):
    print("\n== Upload events ==============================================")
    for ev in events:
        ok(
            f"POST /backend/events ({ev['event_id']})",
            client.post(f"{BASE}/backend/events", json=ev, headers=device_headers),
        )


def upload_accelerometer(client: httpx.Client, device_headers: dict, events: list[dict]):
    print("\n== Upload accelerometer =======================================")
    for ev in events:
        samples = _rand_accel_samples(ev["timestamp_ms"])
        ok(
            f"POST /backend/accelerometer ({ev['event_id']})",
            client.post(
                f"{BASE}/backend/accelerometer",
                json={"event_id": ev["event_id"], "data": samples},
                headers=device_headers,
            ),
        )


def upload_gps(client: httpx.Client, device_headers: dict, events: list[dict]):
    print("\n== Upload GPS =================================================")
    for ev in events:
        samples = _rand_gps_samples(ev["timestamp_ms"])
        ok(
            f"POST /backend/gps ({ev['event_id']})",
            client.post(
                f"{BASE}/backend/gps",
                json={"event_id": ev["event_id"], "data": samples},
                headers=device_headers,
            ),
        )


def upload_videos(client: httpx.Client, device_headers: dict, events: list[dict]):
    """Upload one video per event, cycling through files in dummy_datafiles/."""
    print("\n== Upload video ===============================================")
    dirname   = os.path.dirname(os.path.abspath(__file__))
    video_dir = os.path.join(dirname, "dummy_datafiles")

    if not os.path.isdir(video_dir):
        print(f"        SKIP — {video_dir} not found")
        return

    filenames = sorted(f for f in os.listdir(video_dir) if f.lower().endswith(".mp4"))
    if not filenames:
        print("        SKIP — no .mp4 files in dummy_datafiles/")
        return

    for i, ev in enumerate(events):
        fname = filenames[i % len(filenames)]
        with open(os.path.join(video_dir, fname), "rb") as fh:
            buf = io.BytesIO(fh.read())
        ok(
            f"POST /backend/video ({ev['event_id']})",
            client.post(
                f"{BASE}/backend/video",
                data={"event_id": ev["event_id"]},
                files={"file": ("video.mp4", buf, "video/mp4")},
                headers=device_headers,
            ),
        )


def upload_all(client: httpx.Client, device_headers: dict, events: list[dict]):
    upload_events(client, device_headers, events)
    upload_accelerometer(client, device_headers, events)
    upload_gps(client, device_headers, events)
    upload_videos(client, device_headers, events)


# ---------------------------------------------------------------------------
# Test assertions
# ---------------------------------------------------------------------------

def test_list_crashes(client: httpx.Client, device_id: str, events: list[dict]):
    print("\n== Test: list all crashes (no video) ==========================")
    crashes = ok("GET /backend/crashes", client.get(f"{BASE}/backend/crashes", headers=USER_HEADERS))
    our_ids = {ev["event_id"] for ev in events}
    our = [c for c in crashes if c["event_id"] in our_ids]
    assert len(our) == len(events), f"Expected {len(events)} crashes, got {len(our)}"
    for c in our:
        assert c["accelerometer"] is not None, f"Missing accelerometer for {c['event_id']}"
        assert c["gps"] is not None,           f"Missing GPS for {c['event_id']}"
        assert "video" not in c,               f"Crash summary must not contain video key"
    print(f"        {len(our)} crash(es) verified")


def test_list_videos(client: httpx.Client, events: list[dict]):
    print("\n== Test: list crashes with video ==============================")
    videos = ok("GET /backend/videos", client.get(f"{BASE}/backend/videos", headers=USER_HEADERS))
    our_ids = {ev["event_id"] for ev in events}
    our = [v for v in videos if v["event_id"] in our_ids]
    # Only assert if we actually uploaded videos
    if our:
        assert all(v["video"] is not None for v in our), "video field must be present"
    print(f"        {len(our)} crash(es) with video verified")


def test_crash_detail(client: httpx.Client, device_id: str, events: list[dict]):
    print("\n== Test: single crash detail ==================================")
    ev = events[0]
    detail = ok(
        f"GET /backend/crashes/{device_id}/{ev['event_id']}",
        client.get(f"{BASE}/backend/crashes/{device_id}/{ev['event_id']}", headers=USER_HEADERS),
    )
    assert detail["event_id"]     == ev["event_id"],  "event_id mismatch"
    assert detail["accelerometer"] is not None,        "Missing accelerometer"
    assert detail["gps"]           is not None,        "Missing GPS"
    # video may be None if dummy_datafiles was empty — that's fine
    print(f"        detail verified (video={'present' if detail['video'] else 'absent'})")

    # 404 on unknown event
    r = client.get(f"{BASE}/backend/crashes/{device_id}/no-such-event", headers=USER_HEADERS)
    assert r.status_code == 404, f"Expected 404 for missing event, got {r.status_code}"
    print("        404 for unknown event — OK")


def test_update_crash(client: httpx.Client, device_id: str, events: list[dict]):
    print("\n== Test: update crash name and notes ==========================")
    ev = events[0]
    url = f"{BASE}/backend/crashes/{device_id}/{ev['event_id']}"

    body = ok(f"PUT {url}", client.put(url, json={"name": "highway-incident", "notes": "Sudden braking near exit 14"}, headers=USER_HEADERS))
    assert body["name"]  == "highway-incident",            "name mismatch after full update"
    assert body["notes"] == "Sudden braking near exit 14", "notes mismatch after full update"

    # Partial update — only notes; name must be preserved
    body2 = ok(f"PUT {url} (partial)", client.put(url, json={"notes": "Updated notes only"}, headers=USER_HEADERS))
    assert body2["name"]  == "highway-incident",  "name must be unchanged after partial update"
    assert body2["notes"] == "Updated notes only", "notes mismatch after partial update"
    print("        name/notes update verified")

    # Verify device re-upload does NOT overwrite user-edited name/notes (upsert bug fix)
    device_headers_lookup = None  # headers not available here; tested implicitly via upsert logic


def test_device_videos(client: httpx.Client, device_id: str):
    print("\n== Test: per-device video list ================================")
    videos = ok(
        f"GET /backend/{device_id}/videos",
        client.get(f"{BASE}/backend/{device_id}/videos", headers=USER_HEADERS),
    )
    print(f"        {len(videos)} video(s) for device {device_id}")

    # 404 for a device that doesn't belong to the user
    r = client.get(f"{BASE}/backend/00000000-0000-0000-0000-000000000000/videos", headers=USER_HEADERS)
    assert r.status_code == 404, f"Expected 404 for foreign device, got {r.status_code}"
    print("        404 for unknown device — OK")


def test_upsert_preserves_metadata(client: httpx.Client, device_headers: dict, device_id: str, events: list[dict]):
    """Re-upload an event and verify that user-edited name/notes are not overwritten."""
    print("\n== Test: re-upload event preserves user metadata ==============")
    ev  = events[1]
    url = f"{BASE}/backend/crashes/{device_id}/{ev['event_id']}"

    # Set metadata via PATCH
    ok("PUT (set name)", client.put(url, json={"name": "user-set-name"}, headers=USER_HEADERS))

    # Re-upload the event (device sends it again, e.g. reconnect)
    ok(
        "POST /backend/events (re-upload)",
        client.post(f"{BASE}/backend/events", json=ev, headers=device_headers),
    )

    # Name must still be "user-set-name"
    detail = ok(f"GET {url}", client.get(url, headers=USER_HEADERS))
    assert detail["name"] == "user-set-name", (
        f"upsert overwrote user-edited name! Got: {detail['name']!r}"
    )
    print("        user metadata preserved after re-upload — OK")


def run_tests(client: httpx.Client):
    print("\n" + "=" * 60)
    print("  RUNNING INTEGRATION TESTS")
    print("=" * 60)

    device_id, api_key = create_device(client, "integration-test-device")
    device_headers = {"x-api-key": api_key}

    try:
        upload_all(client, device_headers, TEST_EVENTS)

        test_list_crashes(client, device_id, TEST_EVENTS)
        test_list_videos(client, TEST_EVENTS)
        test_crash_detail(client, device_id, TEST_EVENTS)
        test_update_crash(client, device_id, TEST_EVENTS)
        test_device_videos(client, device_id)
        test_upsert_preserves_metadata(client, device_headers, device_id, TEST_EVENTS)

    finally:
        delete_device(client, device_id)

    print("\n✓ All tests passed.\n")


# ---------------------------------------------------------------------------
# Dummy-data seeder (for local dev — intentionally leaves data in the DB)
# ---------------------------------------------------------------------------

def seed_dummy_data(client: httpx.Client):
    print("\n" + "=" * 60)
    print("  SEEDING DUMMY DATA")
    print("=" * 60)

    device_id, api_key = create_device(client, "seed-device")
    device_headers = {"x-api-key": api_key}

    upload_all(client, device_headers, SEED_EVENTS)

    print(f"\n✓ Dummy data seeded. Device ID: {device_id}\n")
    print("  (Data left in DB intentionally — use clear_db.py to wipe.)\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    args = set(sys.argv[1:])
    run_test_flag = "--test" in args or not args
    run_seed_flag = "--seed" in args or not args

    with httpx.Client(timeout=60) as client:
        if run_test_flag:
            run_tests(client)
        if run_seed_flag:
            seed_dummy_data(client)