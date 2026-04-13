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


## API

See full api documentation at "http://localhost/api/docs"


## Bonus scripts

'test_backend.py' can be used to test or populate the database & storage with dummy data. 
(Or both depending on what functions are commented out)

To run it, you need to provide it with a valid AUTH token and API Base.
The API Base "http://device:8000" can be used if you execute it within the docker thing.