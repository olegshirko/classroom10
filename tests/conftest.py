import asyncio
import os

import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from passlib.context import CryptContext
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import database
from database import Base, get_db
from main import app
from models import Item, User

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://shop_user:shop_pass@localhost:5432/shop_db"
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with async_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    async with async_session() as session:
        items = [
            Item(name="Макбук Эйр M2", price=149900, category="Ноутбуки"),
            Item(name="Макбук Про 14", price=239900, category="Ноутбуки"),
            Item(name="Макбук Про 16", price=329900, category="Ноутбуки"),
            Item(name="Айфон 15", price=89900, category="Телефоны"),
            Item(name="Айфон 15 Про", price=129900, category="Телефоны"),
            Item(name="Айфон 15 Про Макс", price=159900, category="Телефоны"),
            Item(name="Айфон SE", price=54900, category="Телефоны"),
            Item(name="Айпад 10-го поколения", price=49900, category="Планшеты"),
            Item(name="Айпад Эйр", price=74900, category="Планшеты"),
            Item(name="Айпад Про 11", price=99900, category="Планшеты"),
            Item(name="Айпад Про 12.9", price=129900, category="Планшеты"),
            Item(name="АйрПодс 3", price=17900, category="Аксессуары"),
            Item(name="АйрПодс Про 2", price=24900, category="Аксессуары"),
            Item(name="АйрПодс Макс", price=59900, category="Аксессуары"),
            Item(name="Эпл Вотч SE", price=29900, category="Аксессуары"),
            Item(name="Эпл Вотч Сериес 9", price=44900, category="Аксессуары"),
            Item(name="Эпл Вотч Ультра 2", price=79900, category="Аксессуары"),
            Item(name="Эпл ТВ 4К", price=19900, category="Аксессуары"),
        ]
        session.add_all(items)

        admin = User(
            name="Админ", email="admin@shop.com",
            password=pwd_context.hash("admin123"), roles=["admin"]
        )
        customer = User(
            name="Клиент", email="customer@shop.com",
            password=pwd_context.hash("user123"), roles=["customer"]
        )
        session.add_all([admin, customer])
        await session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))

    await engine.dispose()
    await database.engine.dispose()
