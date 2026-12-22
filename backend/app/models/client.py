
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)

    # Business information
    name = Column(String(150), nullable=False)
    legal_name = Column(String(200), nullable=True)
    gstin = Column(String(15), unique=True, index=True, nullable=False)

    # Contact information
    email = Column(String(150), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(String(300), nullable=True)

    # GST information
    state_code = Column(String(2), nullable=True)
    financial_year = Column(String(10), nullable=False)

    # Client status
    is_active = Column(Boolean, default=True, nullable=False)

    # Record creation time
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
