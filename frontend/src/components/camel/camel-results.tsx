import { ExtractionResult } from "@/types/camel";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface CamelResultsProps {
  result: ExtractionResult;
}

export function CamelResults({ result }: CamelResultsProps) {
  // Format number to millions (triệu đồng) — return string WITHOUT unit (unit shown in corner)
  const formatMillions = (value: number | undefined | null) => {
    if (value == null) return "0";
    const millions = Number(value) / 1_000_000;
    return new Intl.NumberFormat("vi-VN", {
      maximumFractionDigits: 1,
      minimumFractionDigits: 0,
    }).format(millions);
  };

  const formatPercentage = (value: number) => `${value.toFixed(2)}%`;

  const getRatioStatus = (ratio: string, value: number) => {
    const thresholds: Record<string, { good: number; warning: number }> = {
      NPL_Ratio: { good: 3, warning: 5 },
      ROA: { good: 1, warning: 0.5 },
      ROE: { good: 10, warning: 5 },
      LDR: { good: 85, warning: 100 },
      CAR_Estimate: { good: 12, warning: 8 },
      LLCR: { good: 100, warning: 80 },
    };

    const threshold = thresholds[ratio];
    if (!threshold) return "secondary";

    if (ratio === "NPL_Ratio" || ratio === "LDR") {
      if (value <= threshold.good) return "secondary";
      if (value <= threshold.warning) return "default";
      return "destructive";
    } else {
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
                {Object.entries(pairs).map(([key, values]) => {
                  const current = values.current ?? 0;
                  const previous = values.previous ?? 0;
                  const change = current - previous;
                  const changePercent =
                    previous !== 0 ? (change / previous) * 100 : 0;

                  return (
                    <tr key={key} className="border-b hover:bg-muted/50">
                      <td className="py-2 pr-4">{getFinancialLabel(key)}</td>
                      <td className="text-right font-mono py-2">
                        {formatMillions(current)}
                      </td>
                      <td className="text-right font-mono py-2 text-muted-foreground">
                        {formatMillions(previous)}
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
                        {formatMillions(change)}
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
      {/* CAMELS Ratios Overview */}
      <div>
        <h3 className="text-lg font-semibold mb-4">Chỉ số CAMELS</h3>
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
                      {key.includes("Ratio") ||
                      key.includes("ROA") ||
                      key.includes("ROE") ||
                      key.includes("CAR") ||
                      key.includes("LDR") ||
                      key.includes("LLCR")
                        ? formatPercentage(value as number)
                        : formatMillions(value as number)}
                    </p>
                    {variant === "secondary" ? (
                      <Badge className="bg-emerald-600 text-white">Tốt</Badge>
                    ) : variant === "default" ? (
                      <Badge className="bg-yellow-400 text-white">Cảnh báo</Badge>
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

      {/* Detailed Financial Data */}
      <Tabs defaultValue="balance-sheet">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="balance-sheet">Bảng Cân đối</TabsTrigger>
          <TabsTrigger value="liquidity">Thanh khoản</TabsTrigger>
          <TabsTrigger value="income">Kết quả KD</TabsTrigger>
          <TabsTrigger value="credit-risk">Nợ xấu</TabsTrigger>
        </TabsList>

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
      </Tabs>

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
                {result.processing_time.toFixed(2)} giây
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
    </div>
  );
}
