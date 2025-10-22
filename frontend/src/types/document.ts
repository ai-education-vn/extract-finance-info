export interface Document {
    id: string;
    filename: string;
    status: 'uploaded' | 'processing' | 'processed' | 'extracting' | 'completed' | 'failed';
    total_pages?: number;
    created_at: string;
    error_message?: string;
    md5?: string;  // Thêm md5
    organization_name?: string;
    credit_rating?: string;
}

export interface ProgressInfo {
    current_step: string;
    progress_percentage: number;
    processed_pages?: number;
    total_pages?: number;
    processing_time?: number;
    camel_ratios_count?: number;
}

