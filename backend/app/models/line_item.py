
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Numeric
)

from app.database import Base


class LineItem(Base):
    __tablename__ = "line_items"

    id = Column(Integer, primary_key=True, index=True)

    # Invoice relationship
    invoice_id = Column(
        Integer,
        ForeignKey("invoices.id"),
        nullable=False,
        index=True
    )

    # Product or service information
    description = Column(String(300), nullable=False)
    hsn_sac_code = Column(String(20), nullable=True)

    # Quantity and pricing
    quantity = Column(Numeric(12, 3), nullable=False, default=1)
    unit = Column(String(30), nullable=True)
    rate = Column(Numeric(14, 2), nullable=False, default=0)

    # Tax information
    taxable_value = Column(Numeric(14, 2), nullable=False, default=0)
    gst_rate = Column(Numeric(5, 2), nullable=False, default=0)

    cgst_amount = Column(Numeric(14, 2), nullable=False, default=0)
    sgst_amount = Column(Numeric(14, 2), nullable=False, default=0)
    igst_amount = Column(Numeric(14, 2), nullable=False, default=0)

    total_amount = Column(Numeric(14, 2), nullable=False, default=0)
