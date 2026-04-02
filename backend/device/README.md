Needed env vars:
- DATABASE_URL
- ROOT_PATH




## Storage.py

Directory layout on disk:
    $UPLOAD_DIR/
        {device_id}/
            {event_id}/
                video.mp4          # overwritten on re-upload
                accelerometer.json
                gps.json


### Helpful Commands (for windows)

> Create a new device
`` curl.exe -X POST http://localhost/api/devices/ -H 'Authorization: Bearer <<<yourtoken>>>' -H 'Content-Type: application/json' -d '{\"name\": \"My Dashcam\"}'     ``

> Upload a video
``curl.exe -X POST http://localhost/api/devices/video -H "x-api-key: <<device>>" -F "event_id=evt-001" -F "file=@yeah.mp4"``

> Upload an event
``curl.exe -X POST http://localhost/api/devices/events -H "x-api-key: <<device>>" -H "Content-Type: application/json" -d '{\"event_id\": \"evt-001\", \"reason\": \"hard_brake\", \"timestamp_ms\": 1700000000000}'``

> Upload an accelorometer
``curl.exe -X POST http://localhost/api/devices/accelerometer `
  -H "x-api-key: <<device>>" `
  -H "Content-Type: application/json" `
  -d '{\"event_id\": \"evt-001\", \"data\": [{\"timestamp_ms\": 1700000000000, \"ax\": 0.1, \"ay\": -0.2, \"az\": 9.8}]}'``

> Upload an gps
``curl.exe -X POST http://localhost/api/devices/gps `
  -H "x-api-key: <<device>>" `
  -H "Content-Type: application/json" `
  -d '{\"event_id\": \"evt-001\", \"data\": [{\"timestamp_ms\": 1700000000000, \"longitude\": 4.8357, \"latitude\": 50.8503}]}'``