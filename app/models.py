from sqlalchemy import Column, String, Float
from app.database import Base


class Record(Base):
    __tablename__ = "records"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    language = Column(String, nullable=False)
    bio = Column(String, nullable=True)
    version = Column(Float, nullable=False)