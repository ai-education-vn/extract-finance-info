import { ExtractionResult } from "@/types/camel";
import { APIResponse, ProcessStartData } from "@/types/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export class ApiClient {
    private baseUrl: string;

    constructor(baseUrl: string = API_BASE_URL) {
        this.baseUrl = baseUrl;
    }

    async uploadDocument(file: File): Promise<APIResponse<Document>> {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${this.baseUrl}/api/v1/documents/upload`, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            throw new Error(`Upload failed: ${response.statusText}`);
        }

        return response.json();
    }

    async processDocument(documentId: string): Promise<APIResponse<ProcessStartData>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/process/${documentId}`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Processing failed: ${response.statusText}`);
        }

        return response.json();
    }

    async extractCamelData(documentId: string): Promise<APIResponse<ExtractionResult>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/extract/${documentId}`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Extraction failed: ${response.statusText}`);
        }

        return response.json();
    }

    async getDocumentStatus(documentId: string): Promise<APIResponse<Document>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/status/${documentId}`);

        if (!response.ok) {
            throw new Error(`Failed to get status: ${response.statusText}`);
        }

        return response.json();
    }

    async getExtractionResult(documentId: string): Promise<APIResponse<ExtractionResult>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/result/${documentId}`);

        if (!response.ok) {
            throw new Error(`Failed to get result: ${response.statusText}`);
        }

        return response.json();
    }

    async listDocuments(): Promise<APIResponse<Document[]>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/list`);
        if (!response.ok) {
            throw new Error(`Failed to list documents: ${response.statusText}`);
        }
        return response.json();
    }
}

export const apiClient = new ApiClient();