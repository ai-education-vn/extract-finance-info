"use client";

import React, { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle, Calculator, RefreshCw } from "lucide-react";
import { ExtractionResult } from "@/types/financial_data";
import { apiClient } from "@/services/api-client";
import { toast } from "sonner";

interface RecalculateRatiosProps {
  result: ExtractionResult;
  onUpdate: (updatedResult: ExtractionResult) => void;
}

export function RecalculateRatios({
  result,
  onUpdate,
}: RecalculateRatiosProps) {
  const [selectedTypes, setSelectedTypes] = useState<string[]>([]);
  const [isRecalculating, setIsRecalculating] = useState(false);

  const availableTypes = [
    {
      value: "camel",
      label: "CAMEL",
      description: "Chỉ số CAMEL (NPL, ROA, ROE, LDR, CAR)",
    },
    {
      value: "basel_ii",
      label: "Basel II",
      description: "Quản lý Rủi ro (PD, LGD, EAD, Recovery Rate)",
    },
  ];

  const handleTypeToggle = (type: string) => {
    setSelectedTypes((prev) =>
      prev.includes(type) ? prev.filter((t) => t !== type) : [...prev, type]
    );
  };

  const handleRecalculate = async () => {
    if (selectedTypes.length === 0) {
      toast.error("Vui lòng chọn ít nhất một loại phân tích");
      return;
    }

    setIsRecalculating(true);
    const to = toast.loading(
      `Đang tính toán lại ${selectedTypes.join(", ").toUpperCase()}...`
    );

    try {
      const response = await apiClient.recalculateRatios(
        result.document_id,
        selectedTypes
      );

      toast.success(
        `Đã tính toán lại thành công: ${selectedTypes
          .join(", ")
          .toUpperCase()}`,
        { id: to }
      );

      // Update parent component with new results
      onUpdate(response.data);

      // Reset selection
      setSelectedTypes([]);
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "Tính toán thất bại";
      toast.error(errorMessage, { id: to });
    } finally {
      setIsRecalculating(false);
    }
  };

  // Check if any ratios look suspicious (might need recalculation)
  const hasSuspiciousRatios = () => {
    const camelRatios = result.camel_ratios || {};
    const baselRatios = result.basel_ii_ratios || {};

    // Check for extremely high values in CAMEL
    const suspiciousCamel = Object.values(camelRatios).some(
      (val) => val > 1000
    );

    // Check Basel II ratios for unrealistic values
    const pd = (baselRatios as number).PD || 0;
    const lgd = (baselRatios as number).LGD || 0;
    const ead = (baselRatios as number).EAD || 0;
    const recovery = (baselRatios as number).Recovery_Rate || 0;

    const suspiciousBasel =
      pd > 50 || // PD > 50% is unrealistic
      lgd > 90 || // LGD > 90% is unrealistic
      ead > 150 || // EAD > 150% is unrealistic
      recovery > 100 || // Recovery > 100% is impossible
      lgd + recovery > 120; // LGD + Recovery should not exceed ~100%

    return suspiciousCamel || suspiciousBasel;
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Calculator className="h-5 w-5" />
          Tính toán lại Chỉ số
          {hasSuspiciousRatios() && (
            <Badge variant="destructive" className="ml-2">
              <AlertTriangle className="h-3 w-3 mr-1" />
              Cần kiểm tra
            </Badge>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {hasSuspiciousRatios() && (
          <div className="p-3 border border-orange-200 bg-orange-50 rounded-lg">
            <div className="flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 text-orange-600 mt-0.5" />
              <div className="text-sm text-orange-800">
                <strong>Phát hiện chỉ số bất thường:</strong> Một số chỉ số có
                giá trị rất cao, có thể do lỗi tính toán. Bạn nên tính toán lại
                để đảm bảo độ chính xác.
              </div>
            </div>
          </div>
        )}

        <div className="space-y-3">
          <p className="text-sm text-muted-foreground">
            Chọn loại phân tích cần tính toán lại:
          </p>

          {availableTypes.map((type) => (
            <div key={type.value} className="flex items-start space-x-2">
              <Checkbox
                id={type.value}
                checked={selectedTypes.includes(type.value)}
                onCheckedChange={() => handleTypeToggle(type.value)}
              />
              <div className="grid gap-1.5 leading-none">
                <label
                  htmlFor={type.value}
                  className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                >
                  {type.label}
                </label>
                <p className="text-xs text-muted-foreground">
                  {type.description}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <Button
            onClick={handleRecalculate}
            disabled={selectedTypes.length === 0 || isRecalculating}
            className="flex items-center gap-2"
          >
            <RefreshCw
              className={`h-4 w-4 ${isRecalculating ? "animate-spin" : ""}`}
            />
            {isRecalculating ? "Đang tính toán..." : "Tính toán lại"}
          </Button>

          {selectedTypes.length > 0 && (
            <div className="flex gap-1">
              {selectedTypes.map((type) => (
                <Badge key={type} variant="outline">
                  {type.toUpperCase()}
                </Badge>
              ))}
            </div>
          )}
        </div>

        <div className="text-xs text-muted-foreground">
          <strong>Lưu ý:</strong> Tính toán lại sẽ sử dụng dữ liệu tài chính đã
          trích xuất sẵn và áp dụng công thức mới nhất để tính các chỉ số.
        </div>
      </CardContent>
    </Card>
  );
}
