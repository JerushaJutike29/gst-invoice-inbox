
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    BigInteger
)
from sqlalchemy.sql import func

from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    # Client who uploaded the document
    client_id = Column(
        Integer,
        ForeignKey("clients.id"),
        nullable=False,
        index=True
    )

    # Uploaded file information
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(BigInteger, nullable=False)

    # File processing status
    status = Column(
        String(30),
        default="uploaded",
        nullable=False
    )

    # Upload timestamp
    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
