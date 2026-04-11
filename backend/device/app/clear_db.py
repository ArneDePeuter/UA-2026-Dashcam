import asyncio
import os
import sys
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = os.getenv("DATABASE_URL", "")
if not DATABASE_URL:
    sys.exit("Set the DATABASE_URL env var.")

# All tables in dependency order — children before parents so FK constraints
# are not violated (TRUNCATE ... CASCADE would also work, but being explicit
# makes it obvious what gets wiped).
TABLES = [
    "video_uploads",
    "accelerometer_uploads",
    "gps_uploads",
    "events",
    "devices",
]


async def clear():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        for table in TABLES:
            await conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
            print(f"  cleared  {table}")
    await engine.dispose()


def main():
    if "--yes" not in sys.argv:
        print("This will delete ALL data from the following tables:")
        for t in TABLES:
            print(f"  • {t}")
        answer = input("\nType 'yes' to continue: ").strip().lower()
        if answer != "yes":
            print("Aborted.")
            sys.exit(0)

    print()
    asyncio.run(clear())
    print("\nDone — all tables cleared.\n")


if __name__ == "__main__":
    main()