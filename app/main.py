import asyncio

from app.logging import setup_logging
from app.scheduler import build_scheduler, init_db


async def main():
    setup_logging("INFO")
    await init_db()

    scheduler = build_scheduler()
    scheduler.start()

    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())