import { ExtractionResult } from "@/types/financial_data";
import { APIResponse, ProcessStartData } from "@/types/api";
import { Document } from "@/types/document";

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

    // ===== UPDATED EXTRACTION METHODS =====

    /** Extract CAMEL data only */
    async extractCamelData(documentId: string): Promise<APIResponse<ExtractionResult>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/extract/${documentId}`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`CAMEL extraction failed: ${response.statusText}`);
        }

        return response.json();
    }

    /** Extract Basel II data only */
    async extractBaselIIData(documentId: string): Promise<APIResponse<ExtractionResult>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/extract/basel-ii/${documentId}`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Basel II extraction failed: ${response.statusText}`);
        }

        return response.json();
    }

    /** Extract both CAMEL and Basel II data */
    async extractComprehensiveData(documentId: string): Promise<APIResponse<ExtractionResult>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/extract/comprehensive/${documentId}`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Comprehensive extraction failed: ${response.statusText}`);
        }

        return response.json();
    }

    // ===== LEGACY METHOD - keep for backward compatibility =====
    /** @deprecated Use extractCamelData, extractBaselIIData, or extractComprehensiveData instead */
    async extractFinancialData(documentId: string): Promise<APIResponse<ExtractionResult>> {
        return this.extractCamelData(documentId);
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

    async listDocuments(sortBy?: string, order?: string, organizationFilter?: string): Promise<APIResponse<Document[]>> {
        const params = new URLSearchParams();
        if (sortBy) params.append('sort_by', sortBy);
        if (order) params.append('order', order);
        if (organizationFilter) params.append('organization_filter', organizationFilter);

        const response = await fetch(`${this.baseUrl}/api/v1/documents/list?${params}`);
        if (!response.ok) throw new Error('Failed to fetch documents');
        return response.json();
    }

    /** Recalculate financial ratios using existing data */
    async recalculateRatios(
        documentId: string,
        analysisTypes: string[]
    ): Promise<APIResponse<ExtractionResult>> {
        const response = await fetch(`${this.baseUrl}/api/v1/documents/recalculate/${documentId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                analysis_types: analysisTypes,
                include_validation: true,
                include_quality_scores: true
            }),
        });

        if (!response.ok) {
            throw new Error(`Recalculation failed: ${response.statusText}`);
        }

        return response.json();
    }
}

export const apiClient = new ApiClient();