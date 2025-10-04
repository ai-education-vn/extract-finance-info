import { ProgressInfo } from "./document";

export interface APIResponse<T> {
    data: T;
    message?: string;
    progress?: ProgressInfo;
}


export type DocumentStatus = 'uploaded' | 'processing' | 'processed' | 'extracting' | 'completed' | 'failed';

export interface ProcessStartData {
  document_id: string;
  status: DocumentStatus;
  websocket_url?: string; // "/ws/{id}" hoặc đầy đủ URL
}

export type ProcessStartResponse = APIResponse<ProcessStartData>;