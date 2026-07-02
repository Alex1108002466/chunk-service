from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db, engine
from app.models import Record
from app import database
from app.service import process_chunk

database.Base.metadata.create_all(bind=engine)

app = FastAPI()


class RecordSchema(BaseModel):
    id: str
    name: str
    language: str
    bio: str | None = None
    version: float


@app.post("/chunk")
async def receive_chunk(data: list[RecordSchema], db: Session = Depends(get_db)):
    if not data:
        raise HTTPException(status_code=400, detail="Пустой чанк")
    items = [item.model_dump() for item in data]
    result = await process_chunk(db, items)
    return {"ok": True, **result}


@app.get("/records")
def get_records(offset: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    records = db.query(Record).offset(offset).limit(limit).all()
    return records


@app.get("/records/count")
def get_count(db: Session = Depends(get_db)):
    count = db.query(Record).count()
    return {"count": count}


@app.get("/")
def root():
    return {"message": "Chunk Service работает!"}