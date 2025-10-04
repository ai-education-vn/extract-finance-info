"use client";

import { useState, useEffect, useRef } from "react";
import Image from "next/image";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Upload, FileText, BarChart3 } from "lucide-react";
import { apiClient } from "@/services/api-client";
import { useWebSocket } from "@/hooks/use-websocket";
import { Document, ProgressInfo } from "@/types/document";
import { ExtractionResult } from "@/types/camel";
import { CamelResults } from "@/components/camel/camel-results";
import { WS_BASE_URL } from "@/lib/constants";
import { toast } from "sonner";

const buildWsUrl = (base: string, id: string) =>
  `${base.replace(/\/+$/, "")}/${id}`;

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [document, setDocument] = useState<Document | null>(null);
  const [progress, setProgress] = useState<ProgressInfo | null>(null);
  const [extractionResult, setExtractionResult] =
    useState<ExtractionResult | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const wsUrl = document ? buildWsUrl(WS_BASE_URL, document.id) : null;
  const { isConnected, lastMessage } = useWebSocket(wsUrl);

  // Handle file selection
  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = event.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      setError(null);
    }
  };

  // Upload document
  const handleUpload = async () => {
    if (!file) return;

    const to = toast.loading("Uploading document...");
    try {
      setIsUploading(true);
      setError(null);
      const response = await apiClient.uploadDocument(file);
      setDocument(response.data);
      setProgress(response.progress || null);
      toast.success("Upload started", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Upload failed";
      setError(msg);
      toast.error(msg, { id: to });
    } finally {
      setIsUploading(false);
    }
  };

  // Start document processing
  const handleProcess = async () => {
    if (!document) return;
    const to = toast.loading("Starting processing...");
    try {
      setError(null);
      await apiClient.processDocument(document.id);
      toast.success("Processing started", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Processing failed";
      setError(msg);
      toast.error(msg, { id: to });
    }
  };

  // Start CAMEL extraction
  const handleExtract = async () => {
    if (!document) return;
    const to = toast.loading("Starting extraction...");
    try {
      setError(null);
      await apiClient.extractCamelData(document.id);
      toast.success("Extraction started", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Extraction failed";
      setError(msg);
      toast.error(msg, { id: to });
    }
  };

  // Get final results when completed
  const handleGetResults = async () => {
    if (!document) return;
    const to = toast.loading("Fetching results...");
    try {
      const response = await apiClient.getExtractionResult(document.id);
      setExtractionResult(response.data);
      toast.success("Results loaded", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to get results";
      setError(msg);
      toast.error(msg, { id: to });
    }
  };

  // prevent re-processing same WS message and avoid repeated status calls
  const lastProcessedWsRef = useRef<string | null>(null);
  const isRefreshingRef = useRef<boolean>(false);

  // ensure each step triggers only once per document
  const processTriggeredRef = useRef<Record<string, boolean>>({});
  const extractTriggeredRef = useRef<Record<string, boolean>>({});
  const resultsFetchedRef = useRef<Record<string, boolean>>({});

  // reset per-document flags when a new document is set
  useEffect(() => {
    if (!document) return;
    const id = document.id;
    // initialize flags if not present
    if (!processTriggeredRef.current[id])
      processTriggeredRef.current[id] = false;
    if (!extractTriggeredRef.current[id])
      extractTriggeredRef.current[id] = false;
    if (!resultsFetchedRef.current[id]) resultsFetchedRef.current[id] = false;
  }, [document?.id]);

  // auto-start processing after upload
  useEffect(() => {
    if (!document) return;
    const id = document.id;
    if (document.status === "uploaded" && !processTriggeredRef.current[id]) {
      processTriggeredRef.current[id] = true;
      // small delay to let UI settle / WS connect
      setTimeout(() => {
        void handleProcess();
      }, 300);
    }
  }, [document?.status]); // run when status changes

  // auto-start extraction after processing completes
  useEffect(() => {
    if (!document) return;
    const id = document.id;
    if (document.status === "processed" && !extractTriggeredRef.current[id]) {
      extractTriggeredRef.current[id] = true;
      setTimeout(() => {
        void handleExtract();
      }, 300);
    }
  }, [document?.status]);

  // auto-fetch results when completed
  useEffect(() => {
    if (!document) return;
    const id = document.id;
    if (document.status === "completed" && !resultsFetchedRef.current[id]) {
      resultsFetchedRef.current[id] = true;
      setTimeout(() => {
        void handleGetResults();
      }, 300);
    }
  }, [document?.status]);

  useEffect(() => {
    if (!lastMessage || !document) return;

    type WsMessage = {
      timestamp?: string;
      document_id?: string;
      progress?: ProgressInfo;
      status?: string;
      [key: string]: unknown;
    };

    let parsed: WsMessage | null = null;
    try {
      parsed = JSON.parse(lastMessage) as WsMessage;
    } catch (err) {
      console.error("Failed to parse WebSocket message:", err);
      return;
    }

    // identify message uniquely (prefer timestamp, fallback to document_id or raw message)
    const msgKey = parsed.timestamp ?? parsed.document_id ?? lastMessage;
    if (lastProcessedWsRef.current === msgKey) {
      // already handled this message — skip
      return;
    }
    lastProcessedWsRef.current = msgKey;

    // update progress if present
    if (parsed.progress) {
      setProgress(parsed.progress);
    }

    // update status immediately from WS payload if available
    if (typeof parsed.status === "string") {
      setDocument((prev) =>
        prev ? { ...prev, status: parsed.status as Document["status"] } : prev
      );
      // show a small toast for status change
      toast(`${parsed.status}`.toUpperCase());
    }

    // When final step reported, refresh authoritative status/result once
    const pct = parsed.progress?.progress_percentage ?? null;
    const wsStatus = parsed.status ?? null;
    const isFinal =
      pct === 100 ||
      ["processed", "completed", "failed"].includes(wsStatus as string);

    if (isFinal && !isRefreshingRef.current) {
      isRefreshingRef.current = true;
      // slight delay to let backend finish writing
      setTimeout(async () => {
        try {
          const statusResp = await apiClient.getDocumentStatus(document.id);
          setDocument(statusResp.data);
          setProgress(statusResp.progress || null);

          if (statusResp.data?.status === "completed") {
            try {
              const resultResp = await apiClient.getExtractionResult(
                document.id
              );
              setExtractionResult(resultResp.data);
              toast.success("Extraction completed");
            } catch (err) {
              console.error("Failed to fetch extraction result:", err);
            }
          }
        } catch (err) {
          console.error("Failed to refresh status after WS update:", err);
        } finally {
          // allow future refreshes for new messages
          isRefreshingRef.current = false;
        }
      }, 800);
    }
  }, [lastMessage]); // depend only on incoming WS message

  // map status -> tailwind classes for buttons
  const statusButtonClasses: Record<string, string> = {
    uploaded: "bg-gray-600 hover:bg-gray-700 text-white",
    processing: "bg-blue-600 hover:bg-blue-700 text-white",
    processed: "bg-amber-600 hover:bg-amber-700 text-white",
    extracting: "bg-indigo-600 hover:bg-indigo-700 text-white",
    completed: "bg-emerald-600 hover:bg-emerald-700 text-white",
    failed: "bg-red-600 hover:bg-red-700 text-white",
  };

  const btnClass = (extra = "") =>
    `${statusButtonClasses[document?.status || ""] || ""} ${extra}`.trim();

  // map status -> tailwind classes for small badge
  const statusBadgeClasses: Record<string, string> = {
    uploaded: "bg-gray-100 text-gray-800",
    processing: "bg-blue-100 text-blue-800",
    processed: "bg-amber-100 text-amber-800",
    extracting: "bg-indigo-100 text-indigo-800",
    completed: "bg-emerald-100 text-emerald-800",
    failed: "bg-red-100 text-red-800",
  };

  const getStatusBadge = (status: string) => {
    const cls = statusBadgeClasses[status] ?? "bg-gray-100 text-gray-800";
    return (
      <span
        className={`inline-block px-2 py-1 rounded-full text-xs font-semibold ${cls}`}
      >
        {status.toUpperCase()}
      </span>
    );
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold mb-2">
          CAMELS Financial Data Extraction
        </h1>
        <p className="text-muted-foreground">
          Upload PDF financial documents to extract CAMELS ratios
        </p>
      </div>

      {/* Upload Section */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5" />
            Upload Document
          </CardTitle>
          <CardDescription>
            Select a PDF financial document for processing
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <Input
              type="file"
              accept=".pdf"
              onChange={handleFileSelect}
              disabled={isUploading}
            />
            <Button
              onClick={handleUpload}
              disabled={!file || isUploading}
              className="min-w-[100px]"
            >
              {isUploading ? "Uploading..." : "Upload"}
            </Button>
          </div>
          {file && (
            <p className="text-sm text-muted-foreground">
              Selected: {file.name} ({(file.size / 1024 / 1024).toFixed(2)} MB)
            </p>
          )}
        </CardContent>
      </Card>

      {/* Document Status */}
      {document && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Document Status
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span>File: {document.filename}</span>
              {getStatusBadge(document.status)}
            </div>

            {document.total_pages && (
              <p className="text-sm text-muted-foreground">
                Total pages: {document.total_pages}
              </p>
            )}

            {/* WebSocket Connection Status */}
            <div className="flex items-center gap-2">
              <div
                className={`w-2 h-2 rounded-full ${
                  isConnected ? "bg-green-500" : "bg-red-500"
                }`}
              />
              <span className="text-sm text-muted-foreground">
                {isConnected ? "Connected" : "Disconnected"}
              </span>
            </div>

            {/* Progress */}
            {progress && (
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>{progress.current_step}</span>
                  <span>{progress.progress_percentage}%</span>
                </div>
                <Progress value={progress.progress_percentage} />
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex gap-2">
              {document.status === "uploaded" && (
                <Button
                  onClick={handleProcess}
                  className={btnClass("min-w-[120px]")}
                >
                  Start Processing
                </Button>
              )}
              {document.status === "processed" && (
                <Button
                  onClick={handleExtract}
                  className={btnClass("min-w-[120px]")}
                >
                  Extract CAMELS Data
                </Button>
              )}
              {document.status === "completed" && (
                <Button
                  onClick={handleGetResults}
                  variant="outline"
                  className={btnClass("min-w-[120px]")}
                >
                  View Results
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Error Display */}
      {error && (
        <Alert className="mb-6" variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Results */}
      {extractionResult && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5" />
              CAMELS Analysis Results
            </CardTitle>
          </CardHeader>
          <CardContent>
            <CamelResults result={extractionResult} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
