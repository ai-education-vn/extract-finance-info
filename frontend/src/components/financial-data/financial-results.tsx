"use client";
import React, { useState, useMemo } from "react";
import { ExtractionResult } from "@/types/financial_data";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { RecalculateRatios } from "./recalculate-ratios";
import { Button } from "@/components/ui/button";
import { Calculator, RefreshCw } from "lucide-react";

interface FinancialResultsProps {
  result: ExtractionResult;
  onUpdate?: (updatedResult: ExtractionResult) => void; // Add optional update callback
}

export function FinancialResults({ result, onUpdate }: FinancialResultsProps) {
  const [showRecalc, setShowRecalc] = useState(false);
  const [activeTab, setActiveTab] = useState("balance-sheet");

  // Format number with Vietnamese thousand separators - keep original value (already in millions)
  const formatFinancialNumber = (value: number | undefined | null) => {
    if (value == null) return "0";
    return new Intl.NumberFormat("vi-VN", {
      maximumFractionDigits: 0,
      minimumFractionDigits: 0,
    }).format(Number(value));
  };

  const formatPercentage = (value: number) => `${value.toFixed(2)}%`;

  // For operational risk capital - format as large number with units
  const formatLargeNumber = (value: number | undefined | null) => {
    if (value == null) return "0";
    const num = Number(value);

    if (num >= 1_000_000) {
      return `${(num / 1_000_000).toFixed(1)} tỷ`;
    } else if (num >= 1_000) {
      return `${(num / 1_000).toFixed(1)} triệu`;
    } else {
      return formatFinancialNumber(num);
    }
  };

  const getRatioStatus = (ratio: string, value: number) => {
    const thresholds: Record<string, { good: number; warning: number }> = {
      NPL_Ratio: { good: 3, warning: 5 },
      ROA: { good: 1, warning: 0.5 },
      ROE: { good: 10, warning: 5 },
      LDR: { good: 85, warning: 100 },
      CAR_Estimate: { good: 12, warning: 8 },
      LLCR: { good: 100, warning: 80 },
      // Basel II Core Indicators
      PD: { good: 3, warning: 7 }, // PD < 3% tốt, 3-7% cảnh báo, >7% kém
      LGD: { good: 30, warning: 50 }, // LGD < 30% tốt, 30-50% cảnh báo, >50% kém
      EAD: { good: 70, warning: 85 }, // EAD < 70% tốt, 70-85% cảnh báo, >85% kém
      Recovery_Rate: { good: 50, warning: 30 }, // Recovery > 50% tốt, 30-50% cảnh báo, <30% kém
    };

    const threshold = thresholds[ratio];
    if (!threshold) return "secondary";

    // Ratios where lower is better
    if (
      ratio === "NPL_Ratio" ||
      ratio === "LDR" ||
      ratio === "PD" ||
      ratio === "LGD" ||
      ratio === "EAD"
    ) {
      if (value <= threshold.good) return "secondary";
      if (value <= threshold.warning) return "default";
      return "destructive";
    } else {
      // Ratios where higher is better (ROA, ROE, Recovery_Rate, etc.)
      if (value >= threshold.good) return "secondary";
      if (value >= threshold.warning) return "default";
      return "destructive";
    }
  };

  const getCamelLabel = (ratio: string) => {
    const labels: Record<string, string> = {
      NPL_Ratio: "Tỷ lệ nợ xấu (NPL)",
      LLCR: "Khả năng bù đắp tổn thất",
      ROA: "Tỷ suất lợi nhuận/Tài sản (ROA)",
      ROE: "Tỷ suất lợi nhuận/Vốn chủ sở hữu (ROE)",
      LDR: "Tỷ lệ cho vay/Huy động (LDR)",
      CAR_Estimate: "Tỷ lệ an toàn vốn (CAR)",
      // Basel II Core Indicators
      PD: "Xác suất vỡ nợ (PD)",
      LGD: "Tỷ lệ tổn thất khi vỡ nợ (LGD)",
      EAD: "Giá trị rủi ro khi vỡ nợ (EAD)",
      Recovery_Rate: "Tỷ lệ thu hồi (Recovery Rate)",
    };
    return labels[ratio] || ratio.replace(/_/g, " ");
  };

  const getFinancialLabel = (key: string) => {
    const labels: Record<string, string> = {
      tong_tai_san: "Tổng tài sản",
      cho_vay_kh: "Cho vay khách hàng",
      du_phong_rrtc: "Dự phòng rủi ro tín dụng",
      tien_gui_kh: "Tiền gửi của khách hàng",
      vcs_huu: "Vốn chủ sở hữu",
      tm_vang_bac: "Tiền mặt, vàng bạc",
      tg_nhnn: "Tiền gửi tại NHNN",
      ck_kinh_doanh: "Chứng khoán kinh doanh",
      thu_nhap_lai: "Thu nhập lãi",
      chi_phi_lai: "Chi phí lãi",
      lai_thuan_dv: "Lãi thuần từ dịch vụ",
      lai_thuan_ngoai_hoi: "Lãi thuần ngoại hối",
      chi_phi_hoat_dong: "Chi phí hoạt động",
      chi_phi_du_phong_rrtc: "Chi phí dự phòng rủi ro tín dụng",
      ln_truoc_thue: "Lợi nhuận trước thuế",
      ln_sau_thue: "Lợi nhuận sau thuế",
      no_duoi_tieu_chuan: "Nợ dưới tiêu chuẩn",
      no_nghi_ngo: "Nợ nghi ngờ",
      no_mat_von: "Nợ có khả năng mất vốn",
      // Basel II labels
      guarantees_issued: "Bảo lãnh phát hành",
      letters_of_credit: "Thư tín dụng",
      other_guarantees: "Bảo lãnh khác",
      other_commitments: "Cam kết khác",
      fx_commitments: "Cam kết ngoại hối",
      derivatives: "Công cụ phái sinh",
      charter_capital: "Vốn điều lệ",
      share_premium: "Thặng dư vốn cổ phần",
      reserves: "Quỹ dự trữ",
      retained_earnings: "Lợi nhuận chưa phân phối",
      minority_interest: "Lợi ích cổ đông thiểu số",
      loans_by_risk_grade: "Cho vay theo phân hạng rủi ro",
      written_off_loans: "Nợ đã xóa",
      recoveries: "Thu hồi nợ",
      specific_provisions: "Dự phòng cụ thể",
      general_provisions: "Dự phòng chung",
      trading_securities: "Chứng khoán kinh doanh",
      fx_trading: "Kinh doanh ngoại hối",
      derivatives_trading: "Kinh doanh phái sinh",
      held_to_maturity: "Nắm giữ đến ngày đáo hạn",
      sovereign_exposure: "Rủi ro chính phủ",
      bank_exposure: "Rủi ro ngân hàng",
      corporate_exposure: "Rủi ro doanh nghiệp",
      retail_exposure: "Rủi ro bán lẻ",
      real_estate_exposure: "Rủi ro bất động sản",
      other_investments: "Đầu tư khác",
    };
    return labels[key] || key.replace(/_/g, " ");
  };

  // derive years (fallback to labels if not present)
  const currentYear =
    result.metadata?.current_year ??
    result.extracted_data?.metadata?.current_year ??
    "Năm hiện tại";
  const previousYear =
    result.metadata?.previous_year ??
    result.extracted_data?.metadata?.previous_year ??
    "Năm trước";

  // Check what analysis types are available - improved logic
  const analysisTypes =
    result.analysis_types ||
    result.extracted_data?.metadata?.analysis_types ||
    [];

  const hasCAMEL =
    result.camel_ratios && Object.keys(result.camel_ratios).length > 0;
  const hasBaselII =
    result.basel_ii_ratios && Object.keys(result.basel_ii_ratios).length > 0;

  // If no analysis_types but we have ratios, infer the types
  const inferredTypes: string[] = [];
  if (hasCAMEL) inferredTypes.push("camel");
  if (hasBaselII) inferredTypes.push("basel_ii");

  const displayAnalysisTypes =
    analysisTypes.length > 0 ? analysisTypes : inferredTypes;

  const tabOptions = useMemo(() => {
    const base = [
      { value: "balance-sheet", label: "Bảng Cân đối" },
      { value: "liquidity", label: "Thanh khoản" },
      { value: "income", label: "Kết quả KD" },
      { value: "credit-risk", label: "Nợ xấu" },
    ];
    if (hasBaselII) {
      base.push({ value: "off-balance", label: "Ngoại bảng" });
      base.push({ value: "capital", label: "Cơ cấu vốn" });
    }
    return base;
  }, [hasBaselII]);

  // Render data table with current/previous columns (adds a top header row for years)
  const renderDataTable = (
    data: Record<string, number | null | undefined> | undefined,
    title: string
  ) => {
    if (!data) return null;

    const pairs: Record<string, { current?: number; previous?: number }> = {};

    Object.entries(data).forEach(([key, value]) => {
      if (key.endsWith("_current")) {
        const baseKey = key.replace("_current", "");
        pairs[baseKey] = pairs[baseKey] || {};
        pairs[baseKey].current = value as number;
      } else if (key.endsWith("_previous")) {
        const baseKey = key.replace("_previous", "");
        pairs[baseKey] = pairs[baseKey] || {};
        pairs[baseKey].previous = value as number;
      } else {
        pairs[key] = pairs[key] || {};
        pairs[key].current = value as number;
      }
    });

    // Filter out empty pairs
    const validPairs = Object.entries(pairs).filter(
      ([_, values]) =>
        values.current !== undefined || values.previous !== undefined
    );

    if (validPairs.length === 0) return null;

    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex justify-between items-center">
            <span>{title}</span>
            <span className="text-sm font-normal text-muted-foreground">
              Đơn vị: Triệu đồng
            </span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-2 font-medium">Chỉ tiêu</th>
                  <th className="text-right py-2 font-medium">{currentYear}</th>
                  <th className="text-right py-2 font-medium">
                    {previousYear}
                  </th>
                  <th className="text-right py-2 font-medium">Thay đổi</th>
                </tr>
              </thead>
              <tbody>
                {validPairs.map(([key, values]) => {
                  const current = values.current ?? 0;
                  const previous = values.previous ?? 0;
                  const change = current - previous;
                  const changePercent =
                    previous !== 0 ? (change / previous) * 100 : 0;

                  return (
                    <tr key={key} className="border-b hover:bg-muted/50">
                      <td className="py-2 pr-4">{getFinancialLabel(key)}</td>
                      <td className="text-right font-mono py-2">
                        {formatFinancialNumber(current)}
                      </td>
                      <td className="text-right font-mono py-2 text-muted-foreground">
                        {formatFinancialNumber(previous)}
                      </td>
                      <td
                        className={`text-right font-mono py-2 ${
                          change > 0
                            ? "text-green-600"
                            : change < 0
                            ? "text-red-600"
                            : "text-gray-600"
                        }`}
                      >
                        {change > 0 ? "+" : ""}
                        {formatFinancialNumber(change)}
                        <br />
                        <span className="text-xs">
                          ({changePercent > 0 ? "+" : ""}
                          {changePercent.toFixed(1)}%)
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="space-y-6">
      {/* Recalculate toggle button (small, click to open/close) */}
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

      {/* Analysis Type Indicator */}
      {displayAnalysisTypes.length > 0 && (
        <div className="flex gap-2 mb-4">
          {displayAnalysisTypes.map((type) => (
            <Badge key={type} variant="outline" className="capitalize">
              {type === "camel"
                ? "CAMEL"
                : type === "basel_ii"
                ? "Basel II (PD/LGD/EAD/Recovery)"
                : type}
            </Badge>
          ))}
        </div>
      )}

      {/* Credit Rating Display */}
      {(() => {
        const rating =
          result.credit_rating ||
          result.CREDIT_RATING ||
          result.extracted_data?.metadata?.credit_rating;

        if (!rating?.grade || rating.grade === "N/A") return null;

        const getRatingColor = (grade: string) => {
          switch (grade) {
            case "AAA":
              return "bg-emerald-50 text-emerald-700 border-emerald-200";
            case "AA":
              return "bg-blue-50 text-blue-700 border-blue-200";
            case "A":
              return "bg-cyan-50 text-cyan-700 border-cyan-200";
            case "BBB":
              return "bg-yellow-50 text-yellow-700 border-yellow-200";
            case "BB":
              return "bg-red-50 text-red-700 border-red-200";
            default:
              return "bg-gray-50 text-gray-700 border-gray-200";
          }
        };

        const getRatingBadgeColor = (grade: string) => {
          switch (grade) {
            case "AAA":
              return "bg-emerald-600 hover:bg-emerald-700 text-white";
            case "AA":
              return "bg-blue-600 hover:bg-blue-700 text-white";
            case "A":
              return "bg-cyan-600 hover:bg-cyan-700 text-white";
            case "BBB":
              return "bg-yellow-600 hover:bg-yellow-700 text-white";
            case "BB":
              return "bg-red-600 hover:bg-red-700 text-white";
            default:
              return "bg-gray-600 hover:bg-gray-700 text-white";
          }
        };

        return (
          <Card
            className={`mb-6 border-2 ${getRatingColor(rating.grade)
              .split(" ")
              .slice(2)
              .join(" ")}`}
          >
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-lg">🏆 Xếp hạng tín dụng</span>
                  <Badge
                    className={`text-xl px-4 py-2 font-bold ${getRatingBadgeColor(
                      rating.grade
                    )}`}
                  >
                    {rating.grade}
                  </Badge>
                  <span className="text-sm text-muted-foreground">
                    ({rating.score}/100 điểm)
                  </span>
                </div>
                {/* {onUpdate && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={async () => {
                      const toastId = toast.loading(
                        "Đang tính lại xếp hạng..."
                      );
                      try {
                        await apiClient.recalculateCreditRating(
                          result.document_id
                        );
                        toast.success("Đã cập nhật xếp hạng tín dụng", {
                          id: toastId,
                        });
                        // Reload results
                        const newResult = await apiClient.getExtractionResult(
                          result.document_id
                        );
                        onUpdate(newResult.data);
                      } catch (error) {
                        toast.error("Cập nhật xếp hạng thất bại", {
                          id: toastId,
                        });
                      }
                    }}
                  >
                    <RefreshCw className="w-4 h-4 mr-1" />
                    Tính lại
                  </Button>
                )} */}
              </CardTitle>
            </CardHeader>
            <CardContent className={getRatingColor(rating.grade)}>
              <div className="mb-4">
                <p className="text-sm font-medium mb-2">📋 Mô tả:</p>
                <p className="text-sm">{rating.description}</p>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="text-center">
                  <div className="text-xs text-muted-foreground mb-1">ROE</div>
                  <div className="font-bold text-lg">
                    {rating.details?.ROE?.toFixed(2) || "N/A"}%
                  </div>
                  <div className="text-xs text-muted-foreground">
                    {rating.details?.ROE > 15
                      ? "✅ Tốt"
                      : rating.details?.ROE > 10
                      ? "⚠️ TB"
                      : "❌ Kém"}
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-xs text-muted-foreground mb-1">CAR</div>
                  <div className="font-bold text-lg">
                    {rating.details?.CAR?.toFixed(2) || "N/A"}%
                  </div>
                  <div className="text-xs text-muted-foreground">
                    {rating.details?.CAR > 10
                      ? "✅ Tốt"
                      : rating.details?.CAR > 8
                      ? "⚠️ TB"
                      : "❌ Kém"}
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-xs text-muted-foreground mb-1">
                    Nợ xấu
                  </div>
                  <div className="font-bold text-lg">
                    {rating.details?.NPL?.toFixed(2) || "N/A"}%
                  </div>
                  <div className="text-xs text-muted-foreground">
                    {rating.details?.NPL < 2
                      ? "✅ Tốt"
                      : rating.details?.NPL < 3
                      ? "⚠️ TB"
                      : "❌ Kém"}
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-xs text-muted-foreground mb-1">CIR</div>
                  <div className="font-bold text-lg">
                    {rating.details?.CIR?.toFixed(2) || "N/A"}%
                  </div>
                  <div className="text-xs text-muted-foreground">
                    {rating.details?.CIR < 50
                      ? "✅ Tốt"
                      : rating.details?.CIR < 60
                      ? "⚠️ TB"
                      : "❌ Kém"}
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t">
                {/* <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>
                    Tiêu chuẩn xếp hạng dựa trên quy định ngân hàng Việt Nam
                  </span>
                  <span>Cập nhật: {new Date().toLocaleDateString()}</span>
                </div> */}
              </div>
            </CardContent>
          </Card>
        );
      })()}

      {/* CAMELS Ratios Overview */}
      {hasCAMEL && (
        <div>
          <h3 className="text-lg font-semibold mb-4">Chỉ số CAMEL</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(result.camel_ratios || {}).map(([key, value]) => {
              const variant = getRatioStatus(key, value as number);
              return (
                <Card key={key}>
                  <CardContent className="p-4">
                    <div className="text-center">
                      <p className="text-sm text-muted-foreground mb-2">
                        {getCamelLabel(key)}
                      </p>
                      <p className="text-2xl font-bold mb-2">
                        {formatPercentage(value as number)}
                      </p>
                      {variant === "secondary" ? (
                        <Badge className="bg-emerald-600 text-white">Tốt</Badge>
                      ) : variant === "default" ? (
                        <Badge className="bg-yellow-400 text-white">
                          Cảnh báo
                        </Badge>
                      ) : (
                        <Badge variant={variant}>Kém</Badge>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      )}

      {/* Basel II Core Indicators Overview */}
      {hasBaselII && (
        <div>
          <h3 className="text-lg font-semibold mb-4">
            Chỉ số Basel II - Quản lý Rủi ro Tín dụng
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {Object.entries(result.basel_ii_ratios || {}).map(
              ([key, value]) => {
                const variant = getRatioStatus(key, value as number);
                return (
                  <Card key={key}>
                    <CardContent className="p-4">
                      <div className="text-center">
                        <p className="text-sm text-muted-foreground mb-2">
                          {getCamelLabel(key)}
                        </p>
                        <p className="text-2xl font-bold mb-2">
                          {formatPercentage(value as number)}
                        </p>
                        {variant === "secondary" ? (
                          <Badge className="bg-emerald-600 text-white">
                            Tốt
                          </Badge>
                        ) : variant === "default" ? (
                          <Badge className="bg-yellow-400 text-white">
                            Cảnh báo
                          </Badge>
                        ) : (
                          <Badge variant={variant}>Kém</Badge>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                );
              }
            )}
          </div>

          {/* Basel II Summary */}
          {/* <Card className="mt-4">
            <CardHeader>
              <CardTitle className="text-base">
                Tóm tắt Rủi ro Tín dụng
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-sm space-y-2">
                <div className="flex justify-between">
                  <span>Expected Loss (EL):</span>
                  <span className="font-mono">
                    {(() => {
                      const pd = (result.basel_ii_ratios as any)?.PD || 0;
                      const lgd = (result.basel_ii_ratios as any)?.LGD || 0;
                      const ead = (result.basel_ii_ratios as any)?.EAD || 0;
                      const el = (pd / 100) * (lgd / 100) * (ead / 100) * 100;
                      return `${el.toFixed(3)}%`;
                    })()}
                  </span>
                </div>
                <div className="text-xs text-muted-foreground">
                  Expected Loss = PD × LGD × EAD
                </div>
              </div>
            </CardContent>
          </Card> */}
        </div>
      )}

      {/* Detailed Financial Data */}
      <div>
        <h3 className="text-lg font-semibold mb-4">
          Dữ liệu Tài chính Chi tiết
        </h3>
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          {/* Mobile: Dropdown select */}
          <div className="sm:hidden mb-4">
            <select
              value={activeTab}
              onChange={(e) => setActiveTab(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-border rounded-md bg-background focus:outline-none focus:ring-2 focus:ring-ring focus:border-transparent"
            >
              {tabOptions.map((tab) => (
                <option key={tab.value} value={tab.value}>
                  {tab.label}
                </option>
              ))}
            </select>
          </div>

          {/* Desktop/Tablet: Horizontal scrollable tabs */}
          <div className="hidden sm:block mb-4">
            <div className="border-b border-border">
              <div className="flex justify-center overflow-x-auto scrollbar-none">
                <div className="flex space-x-8 min-w-max px-1">
                  {tabOptions.map((tab) => (
                    <button
                      key={tab.value}
                      onClick={() => setActiveTab(tab.value)}
                      className={`
                        whitespace-nowrap py-2 px-1 border-b-2 font-medium text-sm transition-colors
                        ${
                          activeTab === tab.value
                            ? "border-primary text-primary"
                            : "border-transparent text-muted-foreground hover:text-foreground hover:border-border"
                        }
                      `}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <TabsContent value="balance-sheet" className="space-y-4">
            {renderDataTable(
              result.extracted_data?.BCTC_COBAN,
              "Bảng Cân đối Kế toán (BCTC Cơ bản)"
            )}
          </TabsContent>

          <TabsContent value="liquidity" className="space-y-4">
            {renderDataTable(
              result.extracted_data?.THANH_KHOAN,
              "Các khoản mục Thanh khoản"
            )}
          </TabsContent>

          <TabsContent value="income" className="space-y-4">
            {renderDataTable(
              result.extracted_data?.KET_QUA_KD,
              "Báo cáo Kết quả Kinh doanh"
            )}
          </TabsContent>

          <TabsContent value="credit-risk" className="space-y-4">
            {renderDataTable(
              result.extracted_data?.NO_XAU,
              "Phân tích Nợ xấu và Rủi ro Tín dụng"
            )}
          </TabsContent>

          {hasBaselII && (
            <>
              <TabsContent value="off-balance" className="space-y-4">
                {renderDataTable(
                  result.extracted_data?.OFF_BALANCE_SHEET,
                  "Tài sản Ngoại bảng"
                )}
                {renderDataTable(
                  result.extracted_data?.CREDIT_RISK,
                  "Quản lý Rủi ro Tín dụng"
                )}
              </TabsContent>

              <TabsContent value="capital" className="space-y-4">
                {renderDataTable(
                  result.extracted_data?.CAPITAL_STRUCTURE,
                  "Cơ cấu Vốn"
                )}
                {renderDataTable(
                  result.extracted_data?.MARKET_RISK,
                  "Rủi ro Thị trường"
                )}
                {renderDataTable(
                  result.extracted_data?.RISK_WEIGHTED_ASSETS,
                  "Tài sản có Rủi ro"
                )}
              </TabsContent>
            </>
          )}
        </Tabs>
      </div>

      {/* Processing Info */}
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
            {/* {result.extracted_data?.metadata?.extraction_version && (
              <div className="flex justify-between items-center">
                <span className="text-sm">Phiên bản trích xuất:</span>
                <span className="text-sm font-medium">
                  v{result.extracted_data.metadata.extraction_version}
                </span>
              </div>
            )} */}
            {(result.data_quality_scores ||
              result.extracted_data?.metadata?.data_quality_scores) && (
              <div className="flex justify-between items-center">
                {/* <span className="text-sm">Chất lượng dữ liệu:</span>
                <div className="flex gap-2">
                  {(result.data_quality_scores?.camel !== undefined ||
                    result.extracted_data?.metadata?.data_quality_scores
                      ?.camel !== undefined) && (
                    <Badge variant="outline">
                      CAMEL:{" "}
                      {(
                        result.data_quality_scores?.camel ||
                        result.extracted_data?.metadata?.data_quality_scores
                          ?.camel ||
                        0
                      ).toFixed(1)}
                      %
                    </Badge>
                  )}
                  {(result.data_quality_scores?.basel_ii !== undefined ||
                    result.extracted_data?.metadata?.data_quality_scores
                      ?.basel_ii !== undefined) && (
                    <Badge variant="outline">
                      Basel II:{" "}
                      {(
                        result.data_quality_scores?.basel_ii ||
                        result.extracted_data?.metadata?.data_quality_scores
                          ?.basel_ii ||
                        0
                      ).toFixed(1)}
                      %
                    </Badge>
                  )}
                </div> */}
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
