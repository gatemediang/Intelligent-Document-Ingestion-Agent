from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()
engine = create_engine("sqlite:///pls_documents.db", echo=False)
Session = sessionmaker(bind=engine)

class Document(Base):
    __tablename__ = "documents"
    id            = Column(String, primary_key=True)
    filename      = Column(String)
    doc_type      = Column(String)
    client_name   = Column(String)
    property_addr = Column(String)
    key_date      = Column(String)
    confidence    = Column(String)
    flags         = Column(Text)
    raw_extract   = Column(Text)
    sha256        = Column(String)       # audit trail from file_validator
    prompt_ver    = Column(String)       # track which prompt produced this
    created_at    = Column(DateTime, default=datetime.utcnow)
    status        = Column(String, default="pending_review")

def init_db():
    Base.metadata.create_all(engine)

if __name__ == "__main__":
    init_db()
    print("Database ready.")
