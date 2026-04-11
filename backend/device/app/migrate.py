import asyncio
import os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = os.environ["DATABASE_URL"]


async def migrate():
    engine = create_async_engine(DATABASE_URL, echo=True)
    async with engine.begin() as conn:
        await conn.execute(text(
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS name VARCHAR"
        ))
        await conn.execute(text(
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS notes TEXT"
        ))
        await conn.execute(text("""
            ALTER TABLE events
                ADD COLUMN IF NOT EXISTS id UUID DEFAULT gen_random_uuid()
        """))
        await conn.execute(text("""
            UPDATE events SET id = gen_random_uuid() WHERE id IS NULL
        """))
        await conn.execute(text("""
            ALTER TABLE events ALTER COLUMN id SET NOT NULL
        """))
        await conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'events_pkey'
                      AND conrelid = 'events'::regclass
                ) THEN
                    ALTER TABLE events DROP CONSTRAINT events_pkey;
                END IF;
            END$$
        """))

        await conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'events_pkey'
                      AND conrelid = 'events'::regclass
                ) THEN
                    ALTER TABLE events ADD CONSTRAINT events_pkey PRIMARY KEY (id);
                END IF;
            END$$
        """))

        await conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'uq_event_device'
                      AND conrelid = 'events'::regclass
                ) THEN
                    ALTER TABLE events
                        ADD CONSTRAINT uq_event_device UNIQUE (event_id, device_id);
                END IF;
            END$$
        """))

        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_events_event_id ON events (event_id)
        """))


        await conn.execute(text("""
            ALTER TABLE video_uploads
                ADD COLUMN IF NOT EXISTS thumbnail_path VARCHAR
        """))

    await engine.dispose()
    print("Migration complete.")


if __name__ == "__main__":
    asyncio.run(migrate())