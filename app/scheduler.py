import asyncio
from zoneinfo import ZoneInfo
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.logging import get_log
from app.db import engine, Base
from app.databroker.postgres import PostgresConn, PostgresDataBroker
from app.scraper.listing import collect_all_card_urls
from app.scraper.parser import AutoRiaCarParser


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def make_broker() -> PostgresDataBroker:
    conn = PostgresConn(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password,
        db=settings.postgres_db,
        tz=settings.app_tz,
    )
    return PostgresDataBroker(conn, dumps_dir=settings.dumps_dir)


@get_log("scrape_job")
async def scrape_job():
    broker = make_broker()
    urls = await collect_all_card_urls(
        settings.start_url,
        concurrency=settings.listing_concurrency,
    )

    async with AutoRiaCarParser() as parser:
        for url in urls:
            await broker.create_new_record(parser, url)

    await broker.remove_old(older_than_days=30)


@get_log("dump_job")
def dump_job():
    broker = make_broker()
    broker.dump()


def build_scheduler() -> AsyncIOScheduler:
    tz = ZoneInfo(settings.app_tz)
    scheduler = AsyncIOScheduler(timezone=tz)

    sh, sm = map(int, settings.scrape_time.split(":"))
    dh, dm = map(int, settings.dump_time.split(":"))

    scheduler.add_job(
        scrape_job,
        CronTrigger(hour=sh, minute=sm, timezone=tz),
        name="daily_scrape",
    )

    scheduler.add_job(
        dump_job,
        CronTrigger(hour=dh, minute=dm, timezone=tz),
        name="daily_dump",
    )

    return scheduler