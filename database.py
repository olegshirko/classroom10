import os

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv

load_dotenv()

# Строка подключения к PostgreSQL. По умолчанию — локальный docker-compose.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://shop_user:shop_pass@localhost:5432/shop_db"
)

# Асинхронный движок SQLAlchemy.
engine = create_async_engine(DATABASE_URL, echo=False)

# Фабрика сессий. expire_on_commit=False нужен для async-работы с объектами
# после коммита (чтобы не было detached instance error).
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей."""
    pass


async def get_db():
    """Dependency: yield сессию БД для FastAPI endpoint."""
    async with AsyncSessionLocal() as session:
        yield session
