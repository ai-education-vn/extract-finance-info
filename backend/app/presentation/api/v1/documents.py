from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from typing import Dict, Any
from ....core.dependencies import get_document_repository, get_upload_use_case, get_process_use_case, get_extract_use_case
from ....application.use_cases.upload_document import UploadDocumentUseCase
from ....application.use_cases.process_document import ProcessDocumentUseCase
from ....application.use_cases.extract_camel_data import ExtractCamelDataUseCase
from ....domain.repositories.document_repository import DocumentRepository
from ...schemas.document import DocumentResponse, ExtractionResponse
from ...schemas.response import StandardResponse

router = APIRouter()

@router.post("/upload", response_model=StandardResponse[DocumentResponse])
async def upload_document(
    file: UploadFile = File(...),
    upload_use_case: UploadDocumentUseCase = Depends(get_upload_use_case)
):
    """Upload a PDF document for processing"""
    try:
        document, total_pages = await upload_use_case.execute(file)
        
        return StandardResponse(
            success=True,
            message="Document uploaded successfully",
            data=DocumentResponse(
                id=document.id,
                filename=document.filename,
                status=document.status.value,
                total_pages=total_pages,
                created_at=document.created_at
            )
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/process/{document_id}", response_model=StandardResponse[Dict[str, Any]])
async def process_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    process_use_case: ProcessDocumentUseCase = Depends(get_process_use_case)
):
    """Process document with Google Document AI"""
    try:
        # Start processing in background
        background_tasks.add_task(process_use_case.execute, document_id)
        
        return StandardResponse(
            success=True,
            message="Document processing started",
            data={"document_id": document_id, "status": "processing"}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@router.post("/extract/{document_id}", response_model=StandardResponse[ExtractionResponse])
async def extract_camel_data(
    document_id: str,
    background_tasks: BackgroundTasks,
    extract_use_case: ExtractCamelDataUseCase = Depends(get_extract_use_case)
):
    """Extract CAMEL data from processed document"""
    try:
        # Start extraction in background
        background_tasks.add_task(extract_use_case.execute, document_id)
        
        return StandardResponse(
            success=True,
            message="CAMEL data extraction started",
            data=ExtractionResponse(document_id=document_id, status="extracting")
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")

@router.get("/status/{document_id}", response_model=StandardResponse[DocumentResponse])
async def get_document_status(
    document_id: str,
    repository: DocumentRepository = Depends(get_document_repository)
):
    """Get document processing status"""
    document = await repository.get_by_id(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return StandardResponse(
        success=True,
        data=DocumentResponse(
            id=document.id,
            filename=document.filename,
            status=document.status.value,
            total_pages=document.total_pages,
            created_at=document.created_at,
            error_message=document.error_message
        )
    )

@router.get("/result/{document_id}", response_model=StandardResponse[ExtractionResponse])
async def get_extraction_result(
    document_id: str,
    repository: DocumentRepository = Depends(get_document_repository)
):
    """Get CAMEL extraction result"""
    result = await repository.get_extraction_result(document_id)
    if not result:
        raise HTTPException(status_code=404, detail="Extraction result not found")
    
    return StandardResponse(
        success=True,
        data=ExtractionResponse(
            document_id=result.document_id,
            status="completed",
            camel_ratios=result.camel_ratios,
            extracted_data=result.extracted_data,
            processing_time=result.processing_time
        )
    )