from pathlib import Path
from platformdirs import user_data_dir
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

data_dir = Path(user_data_dir("policescanner"))
data_dir.mkdir(parents=True, exist_ok=True)
file_path = data_dir / "data.db"
db_link = f"sqlite+aiosqlite:///{file_path.resolve()}"
engine = create_async_engine(db_link)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session() as db:
        try:
            yield db
        finally:
            await db.close()