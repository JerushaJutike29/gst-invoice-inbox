
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    Text,
    Boolean
)
from sqlalchemy.sql import func

from app.database import Base


class ValidationResult(Base):
    __tablename__ = "validation_results"

    id = Column(Integer, primary_key=True, index=True)

    # Related invoice
    invoice_id = Column(
        Integer,
        ForeignKey("invoices.id"),
        nullable=False,
        index=True
    )

    # Validation rule information
    rule_code = Column(String(50), nullable=False)
    rule_name = Column(String(150), nullable=False)

    # Result details
    severity = Column(String(20), nullable=False)
    status = Column(String(30), nullable=False)

    field_name = Column(String(100), nullable=True)
    message = Column(Text, nullable=False)
    expected_value = Column(String(200), nullable=True)
    actual_value = Column(String(200), nullable=True)

    # Whether the issue has been reviewed
    is_resolved = Column(Boolean, default=False, nullable=False)

    # Validation timestamp
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
