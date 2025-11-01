"use client";
import React, { useState } from "react";
import { ExtractionResult } from "@/types/financial_data";
import { Button } from "@/components/ui/button";
import { Calculator } from "lucide-react";
import { RecalculateRatios } from "./recalculate-ratios";
import { AnalysisTypeIndicator } from "./components/analysis-type-indicator";
import { CreditRatingCard } from "./components/credit-rating-card";
import { RatiosOverview } from "./components/ratios-overview";
import { FinancialDataTabs } from "./components/financial-data-tabs";
import { ProcessingInfo } from "./components/processing-info";

interface FinancialResultsProps {
  result: ExtractionResult;
  onUpdate?: (updatedResult: ExtractionResult) => void;
}

export function FinancialResults({ result, onUpdate }: FinancialResultsProps) {
  const [showRecalc, setShowRecalc] = useState(false);

  return (
    <div className="space-y-6">
      {/* Recalculate toggle button */}
      {onUpdate && (
        <div className="flex justify-start">
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setShowRecalc((v) => !v)}
            className="inline-flex items-center gap-2"
          >
            <Calculator
              className={`h-4 w-4 transition-transform ${
                showRecalc ? "rotate-90" : ""
              }`}
            />
            <span className="text-sm">
              {showRecalc ? "Đóng" : "Tính toán lại"}
            </span>
          </Button>
        </div>
      )}

      {onUpdate && showRecalc && (
        <RecalculateRatios result={result} onUpdate={onUpdate} />
      )}

      <AnalysisTypeIndicator result={result} />
      <CreditRatingCard result={result} />
      <RatiosOverview result={result} />
      <FinancialDataTabs result={result} />
      <ProcessingInfo result={result} />
    </div>
  );
}
