"use client";
import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ExtractionResult } from "@/types/financial_data";

interface ProcessingInfoProps {
  result: ExtractionResult;
}

export function ProcessingInfo({ result }: ProcessingInfoProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Thông tin Xử lý</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <span className="text-sm">Mã tài liệu:</span>
            <span className="font-mono text-sm bg-muted px-2 py-1 rounded">
              {result.document_id}
            </span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm">Thời gian xử lý:</span>
            <span className="text-sm font-medium">
              {result.processing_time?.toFixed(2) || 0} giây
            </span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm">Trạng thái:</span>
            <Badge variant="secondary">
              {result.status === "completed" ? "Hoàn thành" : result.status}
            </Badge>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
