from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, WebSocket, WebSocketDisconnect, status
from typing import Dict, Any, List, Optional
from ....domain.entities.document import Document, DocumentStatus
from ....presentation.schemas.document import AnalysisTypeRequest
from ....core.dependencies import get_document_repository, get_upload_use_case, get_process_use_case, get_extract_use_case, get_recalculate_use_case
from ....application.use_cases.upload_document import UploadDocumentUseCase
from ....application.use_cases.process_document import ProcessDocumentUseCase
from ....application.use_cases.extract_camel_data import ExtractCamelDataUseCase
from ....application.use_cases.extract_financial_data import ExtractFinancialDataUseCase
from ....application.use_cases.recalculate_ratios import RecalculateRatiosUseCase
from ....domain.repositories.document_repository import DocumentRepository
from ...schemas.document import DocumentResponse, ExtractionResponse
from ...schemas.response import APIResponse, ProcessingStatus, ProgressInfo, ErrorResponse
from ....infrastructure.websocket.connection_manager import manager
from datetime import datetime, timedelta

router = APIRouter()

@router.post("/upload", response_model=APIResponse[DocumentResponse], status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    upload_use_case: UploadDocumentUseCase = Depends(get_upload_use_case),
    repository: DocumentRepository = Depends(get_document_repository)
):
    """Upload a PDF document for processing"""
    try:
        document, total_pages = await upload_use_case.execute(file)
        
        # Check if this is an existing document (has extraction result)
        existing_result = await repository.get_extraction_result(document.id)
        message = "Document uploaded successfully"
        
        if existing_result:
            message = "Document already exists with completed analysis"
        elif document.status != DocumentStatus.UPLOADED:
            message = "Document already exists, returning existing document"
        
        return APIResponse(
            data=DocumentResponse(
                id=document.id,
                filename=document.filename,
                status=document.status.value,
                total_pages=total_pages,
                created_at=document.created_at,
                md5=document.md5
            ),
            message=message
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Upload failed: {str(e)}")

@router.post("/process/{document_id}", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_202_ACCEPTED)
async def process_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    process_use_case: ProcessDocumentUseCase = Depends(get_process_use_case)
):
    """Process document with Google Document AI"""
    try:
        # Start processing in background
        background_tasks.add_task(process_use_case.execute, document_id)
        
        return APIResponse(
            data={
                "document_id": document_id,
                "status": ProcessingStatus.PROCESSING.value,
                "websocket_url": f"/ws/{document_id}"
            },
            message="Document processing started",
            progress=ProgressInfo(
                current_step="Processing started",
                progress_percentage=0
            )
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Processing failed: {str(e)}")

@router.post("/extract/{document_id}", response_model=APIResponse[ExtractionResponse], status_code=status.HTTP_202_ACCEPTED)
async def extract_camel_data(
    document_id: str,
    background_tasks: BackgroundTasks,
    extract_use_case: ExtractCamelDataUseCase = Depends(get_extract_use_case)
):
    """Extract CAMEL data from processed document"""
    try:
        # Start extraction in background
        background_tasks.add_task(extract_use_case.execute, document_id)
        
        return APIResponse(
            data=ExtractionResponse(
                document_id=document_id,
                status=ProcessingStatus.EXTRACTING.value
            ),
            message="CAMEL data extraction started",
            progress=ProgressInfo(
                current_step="Extraction started",
                progress_percentage=0
            )
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Extraction failed: {str(e)}")

@router.get("/status/{document_id}", response_model=APIResponse[DocumentResponse])
async def get_document_status(
    document_id: str,
    repository: DocumentRepository = Depends(get_document_repository)
):
    """Get document processing status with progress"""
    document = await repository.get_by_id(document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    
    # Get progress info
    progress_info = await repository.get_progress(document_id)
    progress = None
    if progress_info:
        progress_data = progress_info.get("progress_data", {})
        progress = ProgressInfo(
            current_step=progress_data.get("current_step", "Unknown"),
            progress_percentage=progress_data.get("progress_percentage"),
            estimated_time_remaining=progress_data.get("estimated_time_remaining"),
            processed_pages=progress_data.get("processed_pages"),
            total_pages=document.total_pages
        )
    
    return APIResponse(
        data=DocumentResponse(
            id=document.id,
            filename=document.filename,
            status=document.status.value,
            total_pages=document.total_pages,
            created_at=document.created_at,
            error_message=document.error_message,
            md5=document.md5  # Thêm md5
        ),
        progress=progress
    )

@router.get("/result/{document_id}", response_model=APIResponse[ExtractionResponse])
async def get_extraction_result(
    document_id: str,
    repository: DocumentRepository = Depends(get_document_repository)
):
    """Get CAME | Basel II extraction result"""
    result = await repository.get_extraction_result(document_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Extraction result not found")
    basel_ii_ratios = result.metadata.get("basel_ii_ratios", {}) if result.metadata else {}
    analysis_types = result.metadata.get("analysis_types", ["camel"]) if result.metadata else ["camel"]
    data_quality_scores = result.metadata.get("data_quality_scores", {}) if result.metadata else {}
    return APIResponse(
        data=ExtractionResponse(
            document_id=result.document_id,
            status=ProcessingStatus.COMPLETED.value,
            camel_ratios=result.camel_ratios,
            basel_ii_ratios=basel_ii_ratios,  # Add Basel II support
            analysis_types=analysis_types,    # Add analysis types
            data_quality_scores=data_quality_scores,
            extracted_data=result.extracted_data,
            processing_time=result.processing_time
        ),
        message="Trích xuất dữ liệu thành công"
    )

@router.get("/list", response_model=APIResponse[List[DocumentResponse]])
async def list_documents(
    sort_by: Optional[str] = "created_at",  # Thêm parameter sort
    order: Optional[str] = "desc",  # asc hoặc desc
    organization_filter: Optional[str] = None,
    repository: DocumentRepository = Depends(get_document_repository)
):
    """List uploaded documents with sorting options"""
    documents = await repository.get_all(sort_by=sort_by, order=order, organization_filter=organization_filter)
    return APIResponse(
        data=[
            DocumentResponse(
                id=doc.id,
                filename=doc.filename,
                status=doc.status.value,
                total_pages=doc.total_pages,
                created_at=doc.created_at,
                error_message=doc.error_message,
                md5=doc.md5,
                organization_name=doc.organization_name  # Include organization_name
            )
            for doc in documents
        ]
    )

@router.post("/extract/camel/{document_id}", response_model=APIResponse[ExtractionResponse])
async def extract_camel_data(
    document_id: str,
    background_tasks: BackgroundTasks,
    extract_use_case: ExtractFinancialDataUseCase = Depends(get_extract_use_case)
):
    """Extract CAMEL data only"""
    try:
        background_tasks.add_task(extract_use_case.extract_camel_data, document_id)
        
        return APIResponse(
            data=ExtractionResponse(
                document_id=document_id,
                status="extracting"
            ),
            message="CAMEL data extraction started"
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/extract/basel-ii/{document_id}", response_model=APIResponse[ExtractionResponse])
async def extract_basel_ii_data(
    document_id: str,
    background_tasks: BackgroundTasks,
    extract_use_case: ExtractFinancialDataUseCase = Depends(get_extract_use_case)
):
    """Extract Basel II data only"""
    try:
        background_tasks.add_task(extract_use_case.extract_basel_ii_data, document_id)
        
        return APIResponse(
            data=ExtractionResponse(
                document_id=document_id,
                status="extracting"
            ),
            message="Basel II data extraction started"
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/extract/comprehensive/{document_id}", response_model=APIResponse[ExtractionResponse])
async def extract_comprehensive_data(
    document_id: str,
    background_tasks: BackgroundTasks,
    extract_use_case: ExtractFinancialDataUseCase = Depends(get_extract_use_case)
):
    """Extract both CAMEL and Basel II data"""
    try:
        background_tasks.add_task(extract_use_case.extract_comprehensive_data, document_id)
        
        return APIResponse(
            data=ExtractionResponse(
                document_id=document_id,
                status="extracting"
            ),
            message="Comprehensive financial data extraction started"
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
@router.post("/recalculate/{document_id}", response_model=APIResponse[ExtractionResponse])
async def recalculate_financial_ratios(
    document_id: str,
    request: AnalysisTypeRequest,  # {"analysis_types": ["camel", "basel_ii"]}
    recalculate_use_case: RecalculateRatiosUseCase = Depends(get_recalculate_use_case)
):
    """Recalculate financial ratios using existing extracted data"""
    try:
        result = await recalculate_use_case.execute(document_id, request.analysis_types)
        
        # Prepare response data
        basel_ii_ratios = result.metadata.get("basel_ii_ratios", {}) if result.metadata else {}
        analysis_types = result.metadata.get("analysis_types", ["camel"]) if result.metadata else ["camel"]
        
        return APIResponse(
            data=ExtractionResponse(
                document_id=result.document_id,
                status="completed",
                analysis_types=analysis_types,
                camel_ratios=result.camel_ratios,
                basel_ii_ratios=basel_ii_ratios,
                extracted_data=result.extracted_data,
                processing_time=result.processing_time
            ),
            message=f"Ratios recalculated successfully for: {', '.join(request.analysis_types)}"
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                          detail=f"Recalculation failed: {str(e)}")