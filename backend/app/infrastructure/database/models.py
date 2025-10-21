from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    JSON,
    Text,
    Float,
    ForeignKey,
    Boolean,
    MetaData,
)
from sqlalchemy.orm import declarative_base, relationship
import datetime

metadata = MetaData(naming_convention={
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
})

Base = declarative_base(metadata=metadata)

class DocumentModel(Base):
    __tablename__ = "documents"

    id = Column(String(64), primary_key=True, comment="MD5 hash of document content")
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=False, default="application/pdf")
    file_size = Column(Integer, nullable=False)
    status = Column(String(50), nullable=False, default="uploaded")  # Simple string
    total_pages = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    md5_hash = Column(String(64), nullable=False, index=True)
    organization_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)

    # Relationships
    ocr_pages = relationship("OCRPageModel", back_populates="document", cascade="all, delete-orphan")
    extraction_results = relationship("ExtractionResultModel", back_populates="document", cascade="all, delete-orphan")
    progress_records = relationship("ProcessingProgressModel", back_populates="document", cascade="all, delete-orphan")

class OCRPageModel(Base):
    """Store OCR data from Document AI for each page range"""
    __tablename__ = "ocr_pages"

    id = Column(String(36), primary_key=True)
    document_id = Column(String(64), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_range_start = Column(Integer, nullable=False)  # e.g., 1, 16, 31
    page_range_end = Column(Integer, nullable=False)    # e.g., 15, 30, 45
    raw_text = Column(Text, nullable=True)  # Extracted text from OCR
    structured_data = Column(JSON, nullable=True)  # Full OCR response from Document AI
    processing_time = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)

    # Relationship
    document = relationship("DocumentModel", back_populates="ocr_pages")

class ExtractionResultModel(Base):
    __tablename__ = "extraction_results"

    id = Column(String(36), primary_key=True)
    document_id = Column(String(64), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Extended data fields for multiple analysis types
    extracted_data = Column(JSON, nullable=False)  # All extracted data (CAMEL + Basel II)
    camel_ratios = Column(JSON, nullable=True)     # CAMEL specific ratios  
    basel_ii_ratios = Column(JSON, nullable=True)  # NEW: Basel II ratios
    
    # Analysis metadata
    analysis_types = Column(JSON, nullable=True, default=list)  # NEW: ["camel", "basel_ii"]
    data_quality_scores = Column(JSON, nullable=True)  # NEW: Quality scores per analysis type
    
    # Existing fields
    metadata_info = Column(JSON, nullable=True)
    processing_time = Column(Float, nullable=False)
    gemini_model_version = Column(String(50), nullable=True, default="gemini-2.5-flash")
    extraction_version = Column(String(20), nullable=True, default="2.0")  # Update default
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)

    # Relationship
    document = relationship("DocumentModel", back_populates="extraction_results")

class ProcessingProgressModel(Base):
    __tablename__ = "processing_progress"

    id = Column(String(36), primary_key=True)
    document_id = Column(String(64), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), nullable=False)
    progress_data = Column(JSON, nullable=True)
    step_name = Column(String(200), nullable=True)
    progress_percentage = Column(Integer, nullable=True)
    error_details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)

    # Relationship
    document = relationship("DocumentModel", back_populates="progress_records")