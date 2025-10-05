import * as React from "react"
import { Progress } from "./progress";
import { Spinner } from "./spinner";

interface ProcessingIndicatorProps {
  message?: string;
  progress?: number | null;
  showSpinner?: boolean;
  className?: string;
}

export function ProcessingIndicator({
  message = "Đang xử lý...",
  progress,
  showSpinner = true,
  className = "",
}: ProcessingIndicatorProps) {
  return (
    <div className={`space-y-3 ${className}`}>
      <div className="flex items-center gap-3">
        {showSpinner && <Spinner size="sm" />}
        <span className="text-sm font-medium text-foreground">{message}</span>
      </div>
      
      {typeof progress === "number" && (
        <div className="space-y-2">
          <div className="flex justify-between items-center">
            <span className="text-xs text-muted-foreground">Tiến độ</span>
            <span className="text-xs font-medium">{Math.round(progress)}%</span>
          </div>
          <Progress value={progress} className="h-2" />
        </div>
      )}
    </div>
  );
}