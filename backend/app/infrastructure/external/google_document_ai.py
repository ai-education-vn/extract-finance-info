import os
import time
import json
from typing import List, Optional
from google.cloud import documentai
from google.api_core.client_options import ClientOptions
from google.protobuf.json_format import MessageToDict
from ...core.config import settings
import asyncio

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
        """Process specific pages of a document (uses run_in_executor for blocking client.call)"""
        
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
        
        start_time = time.perf_counter()
        loop = asyncio.get_running_loop()
        # run blocking client call in threadpool
        result = await loop.run_in_executor(None, lambda: self.client.process_document(request=request))
        processing_time = time.perf_counter() - start_time
        
        # Convert to dict (non-blocking)
        try:
            doc_dict = MessageToDict(result.document)
        except Exception:
            doc_dict = {"text": result.document.text}
        
        doc_dict["processing_time"] = processing_time
        
        return doc_dict

    async def process_document_in_chunks(
        self,
        document_id: str,
        file_path: str,
        total_pages: int,
        chunk_size: int = None,
        progress_callback = None
    ) -> List[str]:
        if chunk_size is None:
            chunk_size = settings.MAX_PAGES_PER_REQUEST
        
        output_files = []
        output_dir = os.path.join(settings.PROCESSED_DIR, document_id)
        os.makedirs(output_dir, exist_ok=True)
        
        total_chunks = (total_pages + chunk_size - 1) // chunk_size
        
        for chunk_index, start_page in enumerate(range(1, total_pages + 1, chunk_size), 1):
            end_page = min(start_page + chunk_size - 1, total_pages)
            pages = list(range(start_page, end_page + 1))
            
            if progress_callback:
                progress_data = {
                    "current_step": f"Processing pages {start_page}-{end_page}",
                    "progress_percentage": int((chunk_index / total_chunks) * 100),
                    "processed_pages": end_page,
                    "total_pages": total_pages,
                    "chunk": chunk_index,
                    "total_chunks": total_chunks
                }
                await progress_callback(progress_data)
            
            try:
                # Process chunk (process_document_pages uses run_in_executor internally)
                result = await self.process_document_pages(
                    file_path=file_path,
                    pages_to_process=pages
                )
                
                output_filename = f"extracted_document_{start_page:03d}-{end_page:03d}.json"
                output_path = os.path.join(output_dir, output_filename)
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, indent=2, ensure_ascii=False)
                
                output_files.append(output_path)
                print(f"✅ Processed pages {start_page}-{end_page} -> {output_filename}")
                
                # async friendly delay
                if chunk_index < total_chunks:
                    await asyncio.sleep(settings.API_DELAY)
                    
            except Exception as e:
                print(f"❌ Error processing pages {start_page}-{end_page}: {e}")
                continue
        
        if not output_files:
            raise Exception("No pages were processed successfully")
        
        return output_files
    
    async def _rate_limit_delay(self):
        """Add delay between API calls to respect rate limits"""
        import asyncio
        await asyncio.sleep(settings.API_DELAY)