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
import {
  Upload,
  FileText,
  BarChart3,
  Wifi,
  WifiOff,
  RefreshCw,
} from "lucide-react";
import { apiClient } from "@/services/api-client";
import { useWebSocket } from "@/hooks/use-websocket";
import { Document, ProgressInfo } from "@/types/document";
import { ExtractionResult } from "@/types/financial_data";
import { FinancialResults } from "@/components/financial-data/financial-results";
import { ProcessingIndicator } from "@/components/ui/processing-indicator";
import { WS_BASE_URL } from "@/lib/constants";
import { toast } from "sonner";

// frontend max file size 20MB
const MAX_FILE_SIZE = 20 * 1024 * 1024; // 20 MB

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

  // 🔥 THAY ĐỔI: Chỉ kết nối WS khi document không phải completed/failed
  const shouldConnectWs =
    document && !["completed", "failed"].includes(document.status);
  const wsUrl = shouldConnectWs ? buildWsUrl(WS_BASE_URL, document.id) : null;

  const {
    isConnected,
    lastMessage,
    connectionAttempts,
    forceReconnect,
    requestProgress,
  } = useWebSocket(wsUrl);

  // Handle file selection
  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = event.target.files?.[0];
    if (!selectedFile) {
      return;
    }
    if (selectedFile.size > MAX_FILE_SIZE) {
      const mb = (MAX_FILE_SIZE / 1024 / 1024).toFixed(0);
      const msg = `Kích thước file vượt quá ${mb} MB. Vui lòng chọn file nhỏ hơn.`;
      setError(msg);
      toast.error(msg);
      setFile(null);
      return;
    }
    setFile(selectedFile);
    setError(null);
  };

  // Upload document
  const handleUpload = async () => {
    if (!file) return;
    const to = toast.loading("Đang tải tài liệu...");
    try {
      setIsUploading(true);
      setError(null);
      const response = await apiClient.uploadDocument(file);
      setDocument(response.data);
      setProgress(response.progress || null);

      if (response.message?.includes("completed analysis")) {
        toast.success("File đã tồn tại với kết quả phân tích hoàn chỉnh", {
          id: to,
        });

        try {
          const resultResp = await apiClient.getExtractionResult(
            response.data.id
          );
          setExtractionResult(resultResp.data);
          toast.success("Đã tải kết quả có sẵn");
        } catch (err) {
          console.error("Failed to load existing results:", err);
          toast.warning("File đã tồn tại nhưng không thể tải kết quả cũ");
        }
      } else if (response.message?.includes("already exists")) {
        toast.success("File đã tồn tại trong hệ thống", { id: to });
      } else {
        toast.success("Tài liệu đã được tải lên", { id: to });
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Tải lên thất bại";
      setError(msg);
      toast.error(msg, { id: to });
    } finally {
      setIsUploading(false);
    }
  };

  // Start document processing
  const handleProcess = async () => {
    if (!document) return;
    const to = toast.loading("Bắt đầu xử lý...");
    try {
      setError(null);
      await apiClient.processDocument(document.id);
      toast.success("Đã bắt đầu xử lý", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Xử lý thất bại";
      setError(msg);
      toast.error(msg, { id: to });
    }
  };

  // Start comprehensive extraction (CAMEL + Basel II)
  const handleExtract = async () => {
    if (!document) return;
    const to = toast.loading("Bắt đầu trích xuất toàn diện...");
    try {
      setError(null);
      await apiClient.extractComprehensiveData(document.id);
      toast.success("Đã bắt đầu trích xuất toàn diện", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Trích xuất thất bại";
      setError(msg);
      toast.error(msg, { id: to });
    }
  };

  // Get final results when completed
  const handleGetResults = async () => {
    if (!document) return;
    const to = toast.loading("Đang tải kết quả...");
    try {
      const response = await apiClient.getExtractionResult(document.id);
      setExtractionResult(response.data);
      toast.success("Kết quả đã được tải", { id: to });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Không thể tải kết quả";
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

    if (extractionResult && extractionResult.document_id === id) {
      return;
    }

    if (document.status === "uploaded" && !processTriggeredRef.current[id]) {
      processTriggeredRef.current[id] = true;
      setTimeout(() => {
        void handleProcess();
      }, 300);
    }
  }, [document?.status, extractionResult]);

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

  // Handle WebSocket messages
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

    if (parsed.progress?.current_step) {
      console.debug("Progress step:", parsed.progress.current_step);
    }

    const msgKey = parsed.timestamp ?? parsed.document_id ?? lastMessage;
    if (lastProcessedWsRef.current === msgKey) {
      return;
    }
    lastProcessedWsRef.current = msgKey;

    if (parsed.progress) {
      setProgress(parsed.progress);
    }

    if (typeof parsed.status === "string") {
      setDocument((prev) =>
        prev ? { ...prev, status: parsed.status as Document["status"] } : prev
      );

      // Chỉ hiện toast cho major status changes
      const statusMessages: Record<string, string> = {
        processing: "Đang xử lý",
        processed: "Đã xử lý xong",
        extracting: "Đang trích xuất",
        completed: "Hoàn thành",
        failed: "Thất bại",
      };

      const statusMsg =
        statusMessages[parsed.status] || parsed.status.toUpperCase();

      // Chỉ hiện toast cho major changes hoặc completion
      if (
        parsed.progress?.progress_percentage === 100 ||
        ["completed", "failed", "processed"].includes(parsed.status) ||
        parsed.type === "progress_restored"
      ) {
        toast(statusMsg);
      }
    }

    const wsStatus = parsed.status ?? null;
    const isFinal = ["processed", "completed", "failed"].includes(
      wsStatus as string
    );

    if (isFinal && !isRefreshingRef.current) {
      isRefreshingRef.current = true;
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
              toast.success("Trích xuất hoàn thành");
            } catch (err) {
              console.error("Failed to fetch extraction result:", err);
            }
          }
        } catch (err) {
          console.error("Failed to refresh status after WS update:", err);
        } finally {
          isRefreshingRef.current = false;
        }
      }, 800);
    }
  }, [lastMessage, document]);

  // Request progress khi reconnect thành công
  useEffect(() => {
    if (
      isConnected &&
      document &&
      ["processing", "extracting"].includes(document.status)
    ) {
      setTimeout(() => {
        requestProgress();
      }, 500);
    }
  }, [isConnected, document?.status, requestProgress]);

  // Helper function để lấy thông điệp hiển thị dựa trên status
  const getProcessingMessage = (status: string, step?: string) => {
    const statusMessages: Record<string, string> = {
      processing: "Đang xử lý tài liệu...",
      extracting: "Đang trích xuất dữ liệu CAMEL...",
      completed: "Hoàn thành",
      failed: "Xử lý thất bại",
    };

    if (
      step &&
      !step.includes(".json") &&
      !step.toLowerCase().includes("starting file")
    ) {
      return step;
    }

    return statusMessages[status] || "Đang xử lý...";
  };

  // map status -> tailwind classes for badges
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
    const labels: Record<string, string> = {
      uploaded: "Đã tải lên",
      processing: "Đang xử lý",
      processed: "Đã xử lý",
      extracting: "Đang trích xuất",
      completed: "Hoàn thành",
      failed: "Thất bại",
    };

    return (
      <span
        className={`inline-block px-2 py-1 rounded-full text-xs font-semibold ${cls}`}
      >
        {labels[status] || status.toUpperCase()}
      </span>
    );
  };

  const handleResultUpdate = (updatedResult: ExtractionResult) => {
    setExtractionResult(updatedResult);
    toast.success("Kết quả đã được cập nhật");
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold mb-2">
          Nền tảng cung cấp tầm nhìn toàn cảnh về hiệu quả & rủi ro tài chính
          của ngân hàng
        </h1>
      </div>

      {/* Upload Section */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5" />
            Tải lên Tài liệu
          </CardTitle>
          <CardDescription>
            Chọn file PDF báo cáo tài chính để xử lý
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <Input
              type="file"
              accept=".pdf"
              aria-label="Chọn file PDF"
              onChange={handleFileSelect}
              disabled={isUploading}
            />
            <Button
              onClick={handleUpload}
              disabled={!file || isUploading}
              className="min-w-[100px]"
            >
              {isUploading ? "Đang tải..." : "Tải lên"}
            </Button>
          </div>
          <p className="text-sm text-muted-foreground">
            Giới hạn: 20 MB. Chỉ hỗ trợ file PDF.
          </p>
          {file && (
            <p className="text-sm text-muted-foreground">
              Đã chọn: {file.name} ({(file.size / 1024 / 1024).toFixed(2)} MB)
            </p>
          )}
        </CardContent>
      </Card>

      {/* Document Status */}
      {document && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                Trạng thái Tài liệu
              </div>

              {/* 🔥 THAY ĐỔI: Chỉ hiện WS status khi shouldConnectWs = true
              {shouldConnectWs && (
                <div className="flex items-center gap-2">
                  {isConnected ? (
                    <Badge
                      variant="outline"
                      className="text-green-600 border-green-600"
                    >
                      <Wifi className="w-3 h-3 mr-1" />
                      Connected
                    </Badge>
                  ) : (
                    <Badge
                      variant="outline"
                      className="text-red-600 border-red-600"
                    >
                      <WifiOff className="w-3 h-3 mr-1" />
                      Disconnected
                      {connectionAttempts > 0 && ` (${connectionAttempts})`}
                    </Badge>
                  )}

                  {!isConnected && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={forceReconnect}
                      className="h-6 px-2"
                    >
                      <RefreshCw className="w-3 h-3" />
                    </Button>
                  )}
                </div>
              )} */}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span>Tài liệu: {document.filename}</span>
              {getStatusBadge(document.status)}
            </div>

            {document.total_pages && (
              <p className="text-sm text-muted-foreground">
                Tổng số trang: {document.total_pages}
              </p>
            )}

            {/* Progress - chỉ hiện khi đang xử lý */}
            {(document.status === "processing" ||
              document.status === "extracting") &&
            progress ? (
              <ProcessingIndicator
                message={getProcessingMessage(
                  document.status,
                  progress.current_step
                )}
                progress={progress.progress_percentage}
              />
            ) : progress &&
              progress.progress_percentage !== undefined &&
              document.status !== "completed" ? (
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>{progress.current_step}</span>
                  <span>{Math.round(progress.progress_percentage)}%</span>
                </div>
                <Progress value={progress.progress_percentage} />
              </div>
            ) : null}

            {/* Action Buttons */}
            <div className="flex gap-2">
              {document.status === "uploaded" && (
                <Button onClick={handleProcess} className="min-w-[120px]">
                  Bắt đầu Xử lý
                </Button>
              )}
              {document.status === "processed" && (
                <Button onClick={handleExtract} className="min-w-[120px]">
                  Trích xuất Dữ liệu (CAMEL + Basel II)
                </Button>
              )}
              {document.status === "completed" && (
                <Button
                  onClick={handleGetResults}
                  variant="outline"
                  className="min-w-[120px]"
                >
                  Xem Kết quả
                </Button>
              )}
              {document.status === "failed" && (
                <Button
                  onClick={handleProcess}
                  variant="outline"
                  className="min-w-[120px]"
                >
                  Thử lại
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
              Kết quả Phân tích Tài chính
            </CardTitle>
          </CardHeader>
          <CardContent>
            <FinancialResults
              result={extractionResult}
              onUpdate={handleResultUpdate}
            />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
