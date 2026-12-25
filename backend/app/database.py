import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

data_dir = os.environ.get("GST_INVOICE_DATA_DIR")

if data_dir:
    DATA_DIR = Path(data_dir)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_PATH = DATA_DIR / "gst_invoice_box.db"
    DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"
else:
    DATABASE_URL = "sqlite:///./gst_invoice_box.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
