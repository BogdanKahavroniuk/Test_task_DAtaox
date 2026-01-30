from __future__ import annotations

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Car


async def upsert_car(session: AsyncSession, data: dict) -> None:
    """
    UPSERT into cars by unique url.
    No databroker imports here (avoid circular deps).
    """
    stmt = insert(Car).values(**data)

    update_cols = {
        k: getattr(stmt.excluded, k)
        for k in data.keys()
        if k not in ["url", "datetime_found"]
    }

    stmt = stmt.on_conflict_do_update(
        constraint="uq_cars_url",
        set_=update_cols,
    )

    await session.execute(stmt)