import asyncio
import os

from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from database import Base, DATABASE_URL
from models import Item, User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed():
    engine = create_async_engine(DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

    async with AsyncSessionLocal() as session:
        # Seed items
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

        # Seed users
        admin = User(
            name="Админ",
            email="admin@shop.com",
            password=pwd_context.hash("admin123"),
            roles=["admin"],
        )
        customer = User(
            name="Клиент",
            email="customer@shop.com",
            password=pwd_context.hash("user123"),
            roles=["customer"],
        )
        session.add_all([admin, customer])

        await session.commit()

    await engine.dispose()
    print("База данных инициализирована.")


if __name__ == "__main__":
    asyncio.run(seed())
