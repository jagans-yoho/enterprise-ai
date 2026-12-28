from sqlalchemy import Column, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class TenantRecord(Base):
    __tablename__ = "tenant_records"
    __table_args__ = (UniqueConstraint("tenant_id", "external_id", name="uq_tenant_external"),)

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String(64), nullable=False, index=True)
    source = Column(String(32), nullable=False)        
    external_id = Column(String(128), nullable=False)
    content_hash = Column(String(64), nullable=False) 
    payload = Column(JSONB, nullable=False, default=dict)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DeadLetterEvent(Base):
    __tablename__ = "dead_letter_events"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String(64), nullable=False, index=True)
    source = Column(String(32), nullable=False)
    raw_payload = Column(JSONB, nullable=False)
    error_reason = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())