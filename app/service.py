import asyncio
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from app.models import Record
from app.config import CHUNK_SIZE_THRESHOLD

lock = asyncio.Lock()


def update_records(db: Session, data: list[dict]):
    stmt = insert(Record).values(data)
    stmt = stmt.on_conflict_do_update(
        index_elements=["id"],
        set_={
            "name": stmt.excluded.name,
            "language": stmt.excluded.language,
            "bio": stmt.excluded.bio,
            "version": stmt.excluded.version,
        }
    )
    db.execute(stmt)
    db.commit()


def fill_staging(db: Session, data: list[dict]):
    db.execute(text("DROP TABLE IF EXISTS records_staging"))
    db.execute(text("CREATE TABLE records_staging (LIKE records INCLUDING ALL)"))
    db.commit()

    i = 0
    while i < len(data):
        batch = data[i:i + 500]
        db.execute(text(
            "INSERT INTO records_staging (id, name, language, bio, version) "
            "VALUES (:id, :name, :language, :bio, :version) "
            "ON CONFLICT (id) DO NOTHING"
        ), batch)
        i += 500
    db.commit()


def replace_main_table(db: Session):
    try:
        db.execute(text("DROP TABLE records"))
        db.execute(text("ALTER TABLE records_staging RENAME TO records"))
        db.execute(text("ALTER TABLE records RENAME CONSTRAINT records_staging_pkey TO records_pkey"))
        db.commit()
    except Exception as e:
        db.rollback()
        raise e


async def process_chunk(db: Session, data: list[dict]):
    async with lock:
        if len(data) < CHUNK_SIZE_THRESHOLD:
            update_records(db, data)
            return {"strategy": "upsert", "count": len(data)}
        else:
            fill_staging(db, data)
            replace_main_table(db)
            return {"strategy": "staging_swap", "count": len(data)}