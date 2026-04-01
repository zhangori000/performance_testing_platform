from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class DatabaseManager:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.engine = create_async_engine(database_url, future=True)
        self._session_factory = async_sessionmaker(
            self.engine,
            expire_on_commit=False,
        )

    @property
    def session_factory(self) -> async_sessionmaker:
        return self._session_factory

    async def create_schema(self) -> None:
        from perf_control_plane.infrastructure import models  # noqa: F401

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
            await connection.run_sync(_apply_compatibility_migrations)

    async def dispose(self) -> None:
        await self.engine.dispose()


def _apply_compatibility_migrations(connection) -> None:
    inspector = inspect(connection)
    if "saved_test_configs" not in inspector.get_table_names():
        return

    saved_plan_columns = {
        column["name"] for column in inspector.get_columns("saved_test_configs")
    }
    if "is_starred" not in saved_plan_columns:
        connection.execute(
            text(
                "ALTER TABLE saved_test_configs "
                "ADD COLUMN is_starred BOOLEAN NOT NULL DEFAULT FALSE"
            )
        )
