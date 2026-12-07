from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.config import settings

pool: AsyncConnectionPool | None = None


async def init_pool() -> None:
    global pool
    pool = AsyncConnectionPool(
        conninfo=settings.database_url,
        min_size=2,
        max_size=20,
        open=False,
        kwargs={"row_factory": dict_row},
    )
    await pool.open(wait=True)


async def close_pool() -> None:
    global pool
    if pool is not None:
        await pool.close()
        pool = None


@asynccontextmanager
async def get_conn() -> AsyncIterator:
    if pool is None:
        raise RuntimeError("Veritabanı havuzu başlatılmadı.")
    async with pool.connection() as conn:
        async with conn.transaction():
            yield conn


@asynccontextmanager
async def get_rls_conn(
    user_id: str,
    user_role: str,
    *,
    with_enc_key: bool = False,
) -> AsyncIterator:
    if pool is None:
        raise RuntimeError("Veritabanı havuzu başlatılmadı.")
    async with pool.connection() as conn:
        async with conn.transaction():
            await conn.execute("SELECT set_config('app.current_user_id', %s, true)", (str(user_id),))
            await conn.execute("SELECT set_config('app.current_user_role', %s, true)", (str(user_role),))
            if with_enc_key:
                await conn.execute("SELECT set_config('app.enc_key', %s, true)", (settings.notes_enc_key,))
            yield conn
