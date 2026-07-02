import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@db:5432/chunks_db"
)

CHUNK_SIZE_THRESHOLD = 1000