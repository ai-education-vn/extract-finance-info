import json
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, asc, desc
from sqlalchemy.orm import selectinload
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.entities.document import Document, DocumentStatus
from ...domain.entities.extraction_result import ExtractionResult
from ..database.models import DocumentModel, ExtractionResultModel, ProcessingProgressModel, OCRPageModel
from ..websocket.connection_manager import manager

# Múi giờ Việt Nam (UTC+7)
VIETNAM_TZ = timezone(timedelta(hours=7))

class DocumentRepository(DocumentRepository):
    def __init__(self, session: AsyncSession):
        self.session = session
    
    def _get_vietnam_now(self):
        """Get current Vietnam time (UTC+7)"""
        return datetime.now(VIETNAM_TZ)
    
    def _to_domain_document(self, model: DocumentModel) -> Document:
        """Convert DB model to domain entity"""
        if model is None:
            return None
            
        # Simple string status handling
        try:
            status = DocumentStatus(model.status)
        except ValueError:
            status = DocumentStatus.UPLOADED

        # Convert to Vietnam timezone for domain entities
        created_at = model.created_at
        if created_at and created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if created_at:
            created_at = created_at.astimezone(VIETNAM_TZ).replace(tzinfo=None)
        
        updated_at = model.updated_at
        if updated_at and updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        if updated_at:
            updated_at = updated_at.astimezone(VIETNAM_TZ).replace(tzinfo=None)

        return Document(
            id=model.id,
            filename=model.filename,
            file_path=model.file_path,
            mime_type=model.mime_type,
            file_size=model.file_size,
            status=status,
            created_at=created_at or datetime.now(),
            updated_at=updated_at or datetime.now(),
            total_pages=model.total_pages,
            processed_files=None,  # No longer used - OCR data is in database
            error_message=model.error_message,
            md5=model.md5_hash,
            organization_name=model.organization_name 
        )
    
    def _to_domain_extraction_result(self, model: ExtractionResultModel) -> ExtractionResult:
        """Convert DB model to domain entity"""
        created_at = model.created_at
        if created_at and created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if created_at:
            created_at = created_at.astimezone(VIETNAM_TZ).replace(tzinfo=None)
            
        return ExtractionResult(
            document_id=model.document_id,
            extracted_data=model.extracted_data,
            camel_ratios=model.camel_ratios,
            metadata=model.metadata_info or {},
            processing_time=model.processing_time,
            created_at=created_at or datetime.now()
        )
    
    async def save(self, document: Document) -> Document:
        """Save or update document"""
        stmt = select(DocumentModel).where(DocumentModel.id == document.id)
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            existing.filename = document.filename
            existing.file_path = document.file_path
            existing.mime_type = document.mime_type
            existing.file_size = document.file_size
            existing.status = document.status.value  # Simple string value
            existing.updated_at = self._get_vietnam_now()
            existing.total_pages = document.total_pages
            existing.error_message = document.error_message
            existing.md5_hash = document.md5
        else:
            now = self._get_vietnam_now()
            new_doc = DocumentModel(
                id=document.id,
                filename=document.filename,
                file_path=document.file_path,
                mime_type=document.mime_type,
                file_size=document.file_size,
                status=document.status.value,  # Simple string value
                total_pages=document.total_pages,
                error_message=document.error_message,
                md5_hash=document.md5,
                created_at=now,
                updated_at=now
            )
            self.session.add(new_doc)
        
        await self.session.commit()
        return document
    
    async def save_ocr_data(self, document_id: str, page_start: int, page_end: int, 
                           raw_text: str, structured_data: dict, processing_time: float) -> str:
        """Save OCR data for a page range"""
        ocr_id = str(uuid.uuid4())
        
        # Check if OCR data for this range already exists
        stmt = select(OCRPageModel).where(
            OCRPageModel.document_id == document_id,
            OCRPageModel.page_range_start == page_start,
            OCRPageModel.page_range_end == page_end
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            # Update existing
            existing.raw_text = raw_text
            existing.structured_data = structured_data
            existing.processing_time = processing_time
            ocr_id = existing.id
        else:
            # Create new
            ocr_page = OCRPageModel(
                id=ocr_id,
                document_id=document_id,
                page_range_start=page_start,
                page_range_end=page_end,
                raw_text=raw_text,
                structured_data=structured_data,
                processing_time=processing_time,
                created_at=self._get_vietnam_now()
            )
            self.session.add(ocr_page)
        
        await self.session.commit()
        return ocr_id
    
    async def get_ocr_data_for_document(self, document_id: str) -> List[dict]:
        """Get all OCR data for a document"""
        stmt = select(OCRPageModel).where(
            OCRPageModel.document_id == document_id
        ).order_by(OCRPageModel.page_range_start)
        
        result = await self.session.execute(stmt)
        ocr_pages = result.scalars().all()
        
        return [
            {
                "id": page.id,
                "page_range": f"{page.page_range_start}-{page.page_range_end}",
                "raw_text": page.raw_text,
                "structured_data": page.structured_data,
                "processing_time": page.processing_time,
                "created_at": page.created_at
            }
            for page in ocr_pages
        ]
    
    async def get_by_id(self, document_id: str) -> Optional[Document]:
        stmt = select(DocumentModel).where(DocumentModel.id == document_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model:
            return self._to_domain_document(model)
        return None
    
    async def get_by_md5(self, md5: str) -> Optional[Document]:
        stmt = select(DocumentModel).where(DocumentModel.md5_hash == md5)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        if model:
            return self._to_domain_document(model)
        return None

    async def update_status(self, document_id: str, status: str, progress_data: dict = None) -> None:
        """Update document status"""
        stmt = update(DocumentModel).where(DocumentModel.id == document_id).values(
            status=status,  # Simple string
            updated_at=self._get_vietnam_now()
        )
        await self.session.execute(stmt)
        
        # Save progress if provided
        if progress_data:
            await self._save_progress(document_id, status, progress_data)
        
        await self.session.commit()
        
        # Notify WebSocket clients
        try:
            await manager.send_progress_update(document_id, status, progress_data)
        except Exception as e:
            print(f"WebSocket update failed: {e}")
    
    async def _save_progress(self, document_id: str, status: str, progress_data: dict):
        """Save processing progress - update latest or create new"""
        # Get latest progress record
        stmt = select(ProcessingProgressModel).where(
            ProcessingProgressModel.document_id == document_id
        ).order_by(ProcessingProgressModel.updated_at.desc()).limit(1)
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        now = self._get_vietnam_now()
        
        # If latest record is less than 5 seconds old, update it instead of creating new
        if existing:
            # Ensure both datetimes are timezone-aware for comparison
            existing_updated = existing.updated_at
            if existing_updated.tzinfo is None:
                existing_updated = existing_updated.replace(tzinfo=VIETNAM_TZ)
            elif existing_updated.tzinfo != VIETNAM_TZ:
                existing_updated = existing_updated.astimezone(VIETNAM_TZ)
            
            if (now - existing_updated).total_seconds() < 5:
                existing.status = status
                existing.progress_data = progress_data
                existing.step_name = progress_data.get("current_step", "Unknown")
                existing.progress_percentage = progress_data.get("progress_percentage")
                existing.updated_at = now
                if "error" in progress_data:
                    existing.error_details = {"error": progress_data["error"]}
                return
        
        # Create new progress record
        new_progress = ProcessingProgressModel(
            id=str(uuid.uuid4()),
            document_id=document_id,
            status=status,
            progress_data=progress_data,
            step_name=progress_data.get("current_step", "Unknown"),
            progress_percentage=progress_data.get("progress_percentage"),
            error_details={"error": progress_data["error"]} if "error" in progress_data else None,
            created_at=now,
            updated_at=now
        )
        self.session.add(new_progress)
    
    async def get_progress(self, document_id: str) -> Optional[dict]:
        """Get latest progress for document"""
        stmt = select(ProcessingProgressModel).where(
            ProcessingProgressModel.document_id == document_id
        ).order_by(ProcessingProgressModel.updated_at.desc()).limit(1)
        result = await self.session.execute(stmt)
        progress = result.scalar_one_or_none()
        
        if progress:
            # Convert to Vietnam time for response
            updated_at = progress.updated_at
            if updated_at.tzinfo is None:
                updated_at = updated_at.replace(tzinfo=VIETNAM_TZ)
            elif updated_at.tzinfo != VIETNAM_TZ:
                updated_at = updated_at.astimezone(VIETNAM_TZ)
                
            return {
                "status": progress.status,
                "progress_data": progress.progress_data,
                "updated_at": updated_at.isoformat()
            }
        return None
    
    async def save_extraction_result(self, result: ExtractionResult) -> ExtractionResult:
        """Save extraction result"""
        # Check if result exists
        stmt = select(ExtractionResultModel).where(
            ExtractionResultModel.document_id == result.document_id
        )
        db_result = await self.session.execute(stmt)
        existing = db_result.scalar_one_or_none()
        
        if existing:
            # Update existing result
            existing.extracted_data = result.extracted_data
            existing.camel_ratios = result.camel_ratios
            existing.metadata_info = result.metadata
            existing.processing_time = result.processing_time
            existing.created_at = self._get_vietnam_now()
        else:
            # Create new result
            new_result = ExtractionResultModel(
                id=str(uuid.uuid4()),
                document_id=result.document_id,
                extracted_data=result.extracted_data,
                camel_ratios=result.camel_ratios,
                metadata_info=result.metadata,
                processing_time=result.processing_time,
                created_at=self._get_vietnam_now()
            )
            self.session.add(new_result)
        
        await self.session.commit()
        return result
    
    async def get_extraction_result(self, document_id: str) -> Optional[ExtractionResult]:
        """Get extraction result for document"""
        stmt = select(ExtractionResultModel).where(
            ExtractionResultModel.document_id == document_id
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model:
            return self._to_domain_extraction_result(model)
        return None
    
    async def get_all(self, sort_by: str = "created_at", order: str = "desc", organization_filter: Optional[str] = None) -> List[Document]:
        """Get all documents with sorting support"""
        # Allowlist của các trường có thể sort
        allowed = {
            "created_at": "created_at",
            "filename": "filename",
            "organization_name": "organization_name",
            "status": "status"
        }
        col_name = allowed.get(sort_by, "created_at")
        col = getattr(DocumentModel, col_name, DocumentModel.created_at)

        # Determine ordering
        order = (order or "desc").lower()
        order_clause = col.asc() if order == "asc" else col.desc()

        # Build query with optional filter
        stmt = select(DocumentModel)
        
        # Apply organization filter if provided
        if organization_filter:
            stmt = stmt.where(DocumentModel.organization_name.ilike(f"%{organization_filter}%"))
        
        # Apply ordering
        stmt = stmt.order_by(order_clause)
        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._to_domain_document(model) for model in models]
    
    async def has_extraction_result(self, document_id: str) -> bool:
        """Check if extraction result exists"""
        stmt = select(ExtractionResultModel.id).where(
            ExtractionResultModel.document_id == document_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
    
    async def update_organization_name(self, document_id: str, organization_name: str) -> None:
        """Update organization name for document"""
        stmt = update(DocumentModel).where(DocumentModel.id == document_id).values(
            organization_name=organization_name,
            updated_at=self._get_vietnam_now()
        )
        await self.session.execute(stmt)
        await self.session.commit()

    async def get_all_with_extraction(
        self,
        sort_by: str = "created_at",
        order: str = "desc",
        organization_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[tuple]:
        """
        Return list of (Document, ExtractionResult|None) using a single query with outer join.
        Pagination (limit/offset) prevents loading whole DB into memory.
        """
        # allowed sort fields (DB-side)
        allowed = {"created_at": DocumentModel.created_at, "filename": DocumentModel.filename, "organization_name": DocumentModel.organization_name, "status": DocumentModel.status}
        col = allowed.get(sort_by, DocumentModel.created_at)
        order = (order or "desc").lower()
        order_clause = col.asc() if order == "asc" else col.desc()

        # outer join DocumentModel <-> ExtractionResultModel
        stmt = select(DocumentModel, ExtractionResultModel).outerjoin(
            ExtractionResultModel, ExtractionResultModel.document_id == DocumentModel.id
        )
        if organization_filter:
            stmt = stmt.where(DocumentModel.organization_name.ilike(f"%{organization_filter}%"))
        stmt = stmt.order_by(order_clause).limit(limit).offset(offset)

        result = await self.session.execute(stmt)
        rows = result.all()  # list of tuples (DocumentModel, ExtractionResultModel | None)

        out = []
        for doc_model, ext_model in rows:
            doc = self._to_domain_document(doc_model)
            ext = self._to_domain_extraction_result(ext_model) if ext_model else None
            out.append((doc, ext))
        return out