from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    DateTime,
    UniqueConstraint,
    func)
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base




class Car(Base):
    
    
    __tablename__ = "cars"
    __table_args__ = (
        UniqueConstraint("url", name="uq_cars_url"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str | None] = mapped_column(String)
    price_usd: Mapped[int | None] = mapped_column(Integer)
    odometer: Mapped[int | None] = mapped_column(BigInteger)
    username: Mapped[str | None] = mapped_column(String)
    phone_number: Mapped[str | None] = mapped_column(String)
    image_url: Mapped[str | None] = mapped_column(String)
    images_count: Mapped[int | None] = mapped_column(Integer)
    car_number: Mapped[str | None] = mapped_column(String)
    car_vin: Mapped[str | None] = mapped_column(String)

    datetime_found: Mapped[str] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )