"use client";
import React from "react";

interface FinancialIndicatorsProps {
  details: Record<string, number>;
}

export function FinancialIndicators({ details }: FinancialIndicatorsProps) {
  const getIndicatorStatus = (key: string, value: number) => {
    switch (key) {
      case "ROE":
        return value > 12 ? "✅ Tốt" : value > 8 ? "⚠️ TB" : "❌ Kém";
      case "ROA":
        return value > 1 ? "✅ Tốt" : value > 0.5 ? "⚠️ TB" : "❌ Kém";
      case "NIM":
        return value > 3 ? "✅ Tốt" : value > 2 ? "⚠️ TB" : "❌ Kém";
      case "CAR":
        return value > 10 ? "✅ Tốt" : value > 8 ? "⚠️ TB" : "❌ Kém";
      case "NPL":
        return value < 3 ? "✅ Tốt" : value < 5 ? "⚠️ TB" : "❌ Kém";
      case "LDR":
        return value >= 70 && value <= 90 ? "✅ Tốt" : "⚠️ Cần điều chỉnh";
      default:
        return "";
    }
  };

  const indicatorLabels: Record<string, string> = {
    ROE: "ROE",
    ROA: "ROA",
    NIM: "NIM",
    CAR: "CAR",
    NPL: "Nợ xấu",
    LDR: "LDR",
  };

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-4">
      {Object.entries(details).map(([key, value]) => (
        <div key={key} className="text-center p-3 bg-gray-50 rounded-lg">
          <div className="text-xs text-muted-foreground mb-1">
            {indicatorLabels[key] || key}
          </div>
          <div className="font-bold text-lg">{value?.toFixed(2) || "N/A"}%</div>
          <div className="text-xs text-muted-foreground">
            {getIndicatorStatus(key, value)}
          </div>
        </div>
      ))}
    </div>
  );
}
