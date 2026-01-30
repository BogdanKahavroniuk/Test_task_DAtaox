from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_tz: str = Field(default="Europe/Kyiv", alias="APP_TZ")

    scrape_time: str = Field(default="12:00", alias="SCRAPE_TIME")
    dump_time: str = Field(default="12:05", alias="DUMP_TIME")

    start_url: str = Field(
        default="https://auto.ria.com/uk/legkovie/?page=1",
        alias="START_URL",
    )

    listing_concurrency: int = Field(default=10, alias="LISTING_CONCURRENCY")
    detail_concurrency: int = Field(default=4, alias="DETAIL_CONCURRENCY")

    # PostgreSQL
    postgres_host: str = Field(default="db", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="autoria", alias="POSTGRES_DB")
    postgres_user: str = Field(default="autoria", alias="POSTGRES_USER")
    postgres_password: str = Field(default="autoria", alias="POSTGRES_PASSWORD")

    # Dumps
    dumps_dir: str = Field(default="/app/dumps", alias="DUMPS_DIR")

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()