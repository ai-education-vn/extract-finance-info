import os
import time
import json
from typing import List, Optional
from google.cloud import documentai
from google.api_core.client_options import ClientOptions
from google.protobuf.json_format import MessageToDict
from ...core.config import settings

class GoogleDocumentAIService:
    def __init__(self):
        self.project_id = settings.GOOGLE_CLOUD_PROJECT_ID
        self.location = settings.GOOGLE_CLOUD_LOCATION
        self.processor_id = settings.DOCUMENT_AI_PROCESSOR_ID
        
        opts = ClientOptions(api_endpoint=f"{self.location}-documentai.googleapis.com")
        self.client = documentai.DocumentProcessorServiceClient(client_options=opts)
        self.processor_name = self.client.processor_path(
            self.project_id, self.location, self.processor_id
        )
    
    async def process_document_pages(
        self,
        file_path: str,
        pages_to_process: Optional[List[int]] = None,
        mime_type: str = "application/pdf"
    ) -> dict:
        """Process specific pages of a document"""
        
        # Read file
        with open(file_path, "rb") as f:
            file_content = f.read()
        
        raw_document = documentai.RawDocument(content=file_content, mime_type=mime_type)
        
        # Configure process options
        process_options = None
        if pages_to_process:
            process_options = documentai.ProcessOptions(
                individual_page_selector=documentai.ProcessOptions.IndividualPageSelector(
                    pages=pages_to_process
                )
            )
        
        # Create request
        request = documentai.ProcessRequest(
            name=self.processor_name,
            raw_document=raw_document,
            process_options=process_options,
        )
        
        # Process document
        start_time = time.perf_counter()
        result = self.client.process_document(request=request)
        processing_time = time.perf_counter() - start_time
        
        # Convert to dict
        try:
            doc_dict = MessageToDict(result.document)
        except Exception:
            doc_dict = {"text": result.document.text}
        
        doc_dict["processing_time"] = processing_time
        
        return doc_dict
    
    async def process_document_in_chunks(
        self,
        file_path: str,
        total_pages: int,
        chunk_size: int = None
    ) -> List[str]:
        """Process document in chunks and return list of output file paths"""
        
        if chunk_size is None:
            chunk_size = settings.MAX_PAGES_PER_REQUEST
        
        output_files = []
        document_id = os.path.splitext(os.path.basename(file_path))[0]
        
        for start_page in range(1, total_pages + 1, chunk_size):
            end_page = min(start_page + chunk_size - 1, total_pages)
            pages = list(range(start_page, end_page + 1))
            
            # Process chunk
            result = await self.process_document_pages(
                file_path=file_path,
                pages_to_process=pages
            )
            
            # Save result
            output_filename = f"extracted_document_{start_page:03d}-{end_page:03d}.json"
            output_path = os.path.join(settings.PROCESSED_DIR, document_id, output_filename)
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            output_files.append(output_path)
            
            print(f"✅ Processed pages {start_page}-{end_page} -> {output_filename}")
        
        return output_files