
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.databroker.base import DataBroker, DumpResult, CarParser
from app.logging import get_log
from app.db import SessionLocal
from app.models import Car
from app.repository import upsert_car


@dataclass(frozen=True)
class PostgresConn:
    host: str
    port: int
    user: str
    password: str
    db: str
    tz: str = "Europe/Kyiv"


class PostgresDataBroker(DataBroker):
    def __init__(self, conn: PostgresConn, dumps_dir: str):
        self.conn = conn
        self.dumps_dir = dumps_dir
        self._new_db: str | None = None
        self.log = structlog.get_logger().bind(component="PostgresDataBroker")

    def _env(self) -> dict:
        env = os.environ.copy()
        env["PGPASSWORD"] = self.conn.password
        return env

    def _psql_base(self, dbname: str) -> str:
        return f"psql -h {self.conn.host} -p {self.conn.port} -U {self.conn.user} -d {dbname} -v ON_ERROR_STOP=1"

    def _pg_dump_cmd(self, dbname: str, out_path: str) -> str:
        return (
            f"pg_dump -h {self.conn.host} -p {self.conn.port} -U {self.conn.user} {dbname} "
            f"| gzip > {out_path}"
        )

    def _restore_cmd(self, dbname: str, dump_path: str) -> str:
        return f"gunzip -c {dump_path} | {self._psql_base(dbname)}"

    def _run(self, cmd: str) -> None:
        subprocess.run(["bash", "-lc", cmd], check=True, env=self._env())
        
        
    @get_log("db_dump")
    def dump(self) -> DumpResult:
        os.makedirs(self.dumps_dir, exist_ok=True)
        tz = ZoneInfo(self.conn.tz)
        ts = datetime.now(tz).strftime("%Y-%m-%d_%H-%M-%S")
        out_path = os.path.join(self.dumps_dir, f"{self.conn.db}_dump_{ts}.sql.gz")

        self._run(self._pg_dump_cmd(self.conn.db, out_path))
        self.log.info("dump_created", path=out_path)
        return DumpResult(path=out_path)

    @get_log("db_create_new")
    def create_new_db(self) -> None:
        tz = ZoneInfo(self.conn.tz)
        ts = datetime.now(tz).strftime("%Y%m%d_%H%M%S")
        new_db = f"{self.conn.db}_new_{ts}"
        self._new_db = new_db

        cmd = (
            f"{self._psql_base('postgres')} -c "
            f"\"CREATE DATABASE \\\"{new_db}\\\" OWNER \\\"{self.conn.user}\\\";\""
        )
        self._run(cmd)
        self.log.info("new_db_created", new_db=new_db)

    @get_log("db_load_new")
    def load_new(self, dump_path: str) -> None:
        if not self._new_db:
            raise RuntimeError("create_new_db() must be called before load_new().")

        self._run(self._restore_cmd(self._new_db, dump_path))
        self.log.info("new_db_loaded", new_db=self._new_db, dump_path=dump_path)

  
    @get_log("db_create_record")
    async def create_new_record(self, parser: CarParser, url: str) -> None:
        """
        parser.parse(url) -> dict with required fields
        then UPSERT into cars (no duplicates by url)
        """
        data = await parser.parse(url)

        if not data or not data.get("url"):
            raise ValueError("Parser returned empty data or missing 'url'")
    
        data["url"] = url

        async with SessionLocal() as session: 
            await upsert_car(session, data)
            await session.commit()

        self.log.info("record_upserted", url=url)

    @get_log("db_remove_old_records")
    async def remove_old(self, older_than_days: int) -> int:
        """
        Deletes old records from main DB by datetime_found.
        Returns deleted rows count.
        """
        if older_than_days <= 0:
            raise ValueError("older_than_days must be > 0")

        # interval is dynamic → use SQL text safely
        interval_sql = text(f"NOW() - INTERVAL '{older_than_days} days'")

        stmt = delete(Car).where(Car.datetime_found < interval_sql)

        async with SessionLocal() as session:
            res = await session.execute(stmt)
            await session.commit()

        deleted = int(res.rowcount or 0)
        self.log.info("old_records_deleted", older_than_days=older_than_days, deleted=deleted)
        return deleted



    @get_log("db_remove_old_dbs")
    def remove_old_dbs(self) -> None:
        base = self.conn.db
        keep = self._new_db

        list_cmd = (
            f"{self._psql_base('postgres')} -t -c "
            f"\"SELECT datname FROM pg_database WHERE datname LIKE '{base}_new_%';\""
        )
        p = subprocess.run(["bash", "-lc", list_cmd], env=self._env(), capture_output=True, text=True)
        p.check_returncode()
        dbs = [line.strip() for line in p.stdout.splitlines() if line.strip()]

        for dbname in dbs:
            if keep and dbname == keep:
                continue

            drop_cmd = (
                f"{self._psql_base('postgres')} -c "
                f"\"SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                f"WHERE datname = '{dbname}' AND pid <> pg_backend_pid();\""
                f" && "
                f"{self._psql_base('postgres')} -c "
                f"\"DROP DATABASE IF EXISTS \\\"{dbname}\\\";\""
            )
            self._run(drop_cmd)
            self.log.info("old_db_removed", dbname=dbname)