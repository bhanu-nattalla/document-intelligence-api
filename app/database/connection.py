from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database.db_models import Base


@lru_cache
def get_session_factory(database_url: str) -> sessionmaker[Session]:
    """One engine (connection pool) per database URL for the whole process."""
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)  # creates missing tables; it does not migrate
    return sessionmaker(engine, expire_on_commit=False)
