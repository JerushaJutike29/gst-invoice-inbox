
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Date,
    Numeric,
    DateTime
)
from sqlalchemy.sql import func

from app.database import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)

    # Client and source document
    client_id = Column(
        Integer,
        ForeignKey("clients.id"),
        nullable=False,
        index=True
    )

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False
    )

    # Supplier information
    supplier_name = Column(String(200), nullable=True)
    supplier_gstin = Column(String(15), nullable=False)

    # Buyer information
    buyer_name = Column(String(200), nullable=True)
    buyer_gstin = Column(String(15), nullable=True)

    # Invoice details
    invoice_number = Column(String(100), nullable=False)
    invoice_date = Column(Date, nullable=False)

    # Financial information
    taxable_value = Column(Numeric(14, 2), nullable=False, default=0)
    cgst_amount = Column(Numeric(14, 2), nullable=False, default=0)
    sgst_amount = Column(Numeric(14, 2), nullable=False, default=0)
    igst_amount = Column(Numeric(14, 2), nullable=False, default=0)
    total_tax = Column(Numeric(14, 2), nullable=False, default=0)
    total_amount = Column(Numeric(14, 2), nullable=False, default=0)

    # Extraction and review status
    extraction_status = Column(
        String(30),
        default="pending",
        nullable=False
    )

    review_status = Column(
        String(30),
        default="pending",
        nullable=False
    )

    # Record creation time
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
