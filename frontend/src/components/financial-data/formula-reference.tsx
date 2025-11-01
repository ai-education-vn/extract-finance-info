"use client";
import React, { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export function FormulaReference() {
  const [activeTab, setActiveTab] = useState<string>("camel-formulas");

  const camelFormulas = [
    {
      name: "ROA (Return on Assets)",
      formula: "ROA = (Lợi nhuận sau thuế / Tổng tài sản) × 100%",
      description: "Đo lường hiệu quả sử dụng tài sản để tạo ra lợi nhuận",
      goodThreshold: "≥ 1.5%",
      warningThreshold: "0.5% - 1.5%",
      poorThreshold: "< 0.5%",
    },
    {
      name: "ROE (Return on Equity)",
      formula: "ROE = (Lợi nhuận sau thuế / Vốn chủ sở hữu) × 100%",
      description: "Đo lường khả năng sinh lời cho chủ sở hữu/vốn chủ sở hữu",
      goodThreshold: "> 18%",
      warningThreshold: "5% - 18%",
      poorThreshold: "< 5%",
    },
    {
      name: "NII (Net Interest Income)",
      formula: "NII = (Thu nhập lãi thuần / Tổng tài sản) × 100%",
      description:
        "Thu nhập lãi thuần so với tổng tài sản (đo lường hiệu quả hoạt động lãi)",
      goodThreshold: "≥ 3%",
      warningThreshold: "1% - 3%",
      poorThreshold: "< 1%",
    },
    {
      name: "NPL Ratio (Non-Performing Loan)",
      formula:
        "NPL = (Nợ Nhóm 3 + Nợ Nhóm 4 + Nợ Nhóm 5) / Cho vay khách hàng × 100%",
      description: "Tỷ lệ nợ xấu phản ánh chất lượng danh mục cho vay",
      goodThreshold: "< 2%",
      warningThreshold: "2% - 5%",
      poorThreshold: "> 5%",
    },
    {
      name: "LDR (Loan-to-Deposit Ratio)",
      formula: "LDR = Cho vay khách hàng / Tiền gửi khách hàng × 100%",
      description: "Đo lường thanh khoản và khả năng cho vay",
      goodThreshold: "70% - 90%",
      warningThreshold: "60% - 70% hoặc 90% - 110%",
      poorThreshold: "< 60% hoặc > 110%",
    },
    {
      name: "CAR (Capital Adequacy Ratio) - custom",
      formula:
        "CAR = (Vốn điều lệ + Các quỹ dự trữ + Lợi nhuận chưa phân phối) / (Cho vay khách hàng + Chứng khoán đầu tư + Bảo lãnh khác) × 100%",
      description:
        "Tỷ lệ đánh giá khả năng chịu đựng rủi ro vốn dựa trên cấu trúc vốn so với tài sản rủi ro (theo công thức yêu cầu)",
      goodThreshold: "≥ 12%",
      warningThreshold: "8% - 12%",
      poorThreshold: "< 8%",
    },
  ];

  const camelsScoring = [
    {
      component: "C - Capital (Vốn)",
      indicator: "ROA",
      description: "Đánh giá hiệu quả sử dụng tài sản",
      scoring: {
        1: "ROA ≥ 1.5% - Rất tốt",
        2: "ROA 1.0-1.5% - Tốt",
        3: "ROA 0.5-1.0% - Trung bình",
        4: "ROA 0.2-0.5% - Yếu",
        5: "ROA < 0.2% - Rất yếu",
      },
    },
    {
      component: "A - Asset Quality (Chất lượng tài sản)",
      indicator: "NPL Ratio",
      description: "Đánh giá chất lượng danh mục cho vay",
      scoring: {
        1: "NPL < 2% - Rất tốt",
        2: "NPL 2-3% - Tốt",
        3: "NPL 3-5% - Trung bình",
        4: "NPL 5-8% - Yếu",
        5: "NPL > 8% - Rất yếu",
      },
    },
    {
      component: "M - Management (Quản lý)",
      indicator: "ROE",
      description: "Đánh giá hiệu quả quản lý và điều hành",
      scoring: {
        1: "ROE > 18% - Rất tốt",
        2: "ROE 12-18% - Tốt",
        3: "ROE 8-12% - Trung bình",
        4: "ROE 5-8% - Yếu",
        5: "ROE < 5% - Rất yếu",
      },
    },
    {
      component: "E - Earnings (Thu nhập)",
      indicator: "NIM",
      description: "Đánh giá khả năng sinh lời từ hoạt động lãi",
      scoring: {
        1: "NIM ≥ 4% - Rất tốt",
        2: "NIM 3-4% - Tốt",
        3: "NIM 2-3% - Trung bình",
        4: "NIM 1-2% - Yếu",
        5: "NIM < 1% - Rất yếu",
      },
    },
    {
      component: "L - Liquidity (Thanh khoản)",
      indicator: "LDR",
      description: "Đánh giá khả năng thanh toán và thanh khoản",
      scoring: {
        1: "LDR 70-90% - Rất tốt",
        2: "LDR 60-70% hoặc 90-100% - Tốt",
        3: "LDR 50-60% hoặc 100-110% - Trung bình",
        4: "LDR 40-50% hoặc 110-120% - Yếu",
        5: "LDR < 40% hoặc > 120% - Rất yếu",
      },
    },
    {
      component: "S - Sensitivity (Nhạy cảm rủi ro)",
      indicator: "CAR",
      description: "Đánh giá khả năng chống chịu rủi ro",
      scoring: {
        1: "CAR ≥ 12% - Rất tốt",
        2: "CAR 10-12% - Tốt",
        3: "CAR 8-10% - Trung bình",
        4: "CAR 6-8% - Yếu",
        5: "CAR < 6% - Rất yếu",
      },
    },
  ];

  const overallRating = [
    {
      grade: "Loại 1",
      scoreRange: "1.0 - 1.5",
      description: "Rất tốt - Hoạt động rất hiệu quả, rủi ro thấp",
      color: "text-emerald-600",
    },
    {
      grade: "Loại 2",
      scoreRange: "1.5 - 2.5",
      description: "Tốt - Hoạt động ổn định, có một số điểm cần cải thiện",
      color: "text-blue-600",
    },
    {
      grade: "Loại 3",
      scoreRange: "2.5 - 3.5",
      description: "Trung bình - Cần theo dõi chặt chẽ, có rủi ro tiềm ẩn",
      color: "text-yellow-600",
    },
    {
      grade: "Loại 4",
      scoreRange: "3.5 - 4.5",
      description: "Yếu - Có vấn đề nghiêm trọng, cần biện pháp khắc phục",
      color: "text-orange-600",
    },
    {
      grade: "Loại 5",
      scoreRange: "4.5 - 5.0",
      description: "Rất yếu - Rủi ro cao, cần can thiệp ngay lập tức",
      color: "text-red-600",
    },
  ];

  return (
    <div className="space-y-6 p-4 sm:p-6 max-w-7xl mx-auto">
      <div className="text-center mb-6">
        <h1 className="text-3xl sm:text-4xl font-bold mb-2 text-gray-900">
          📊 Bảng Quy Đổi & Công Thức CAMELS
        </h1>
        <p className="text-sm sm:text-lg text-muted-foreground max-w-3xl mx-auto">
          Công thức, thang điểm và xếp hạng CAMELS — giao diện đơn giản,
          responsive
        </p>
      </div>

      {/* Mobile: select for tabs */}
      <div className="sm:hidden mb-4">
        <select
          value={activeTab}
          onChange={(e) => setActiveTab(e.target.value)}
          className="w-full px-3 py-2 text-sm border rounded-md bg-white"
          aria-label="Chọn tab"
        >
          <option value="camel-formulas">Công thức CAMELS</option>
          <option value="camels-scoring">Thang điểm</option>
          <option value="overall-rating">Xếp hạng</option>
        </select>
      </div>

      <Tabs
        value={activeTab}
        onValueChange={(v) => setActiveTab(v)}
        className="w-full"
      >
        <TabsList className="hidden sm:flex gap-2 w-full max-w-lg mx-auto justify-between">
          <TabsTrigger value="camel-formulas">Công thức CAMELS</TabsTrigger>
          <TabsTrigger value="camels-scoring">Thang điểm CAMELS</TabsTrigger>
          <TabsTrigger value="overall-rating">Xếp hạng CAMELS</TabsTrigger>
        </TabsList>

        <TabsContent value="camel-formulas" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>🧮 Công thức CAMELS</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {camelFormulas.map((f, i) => (
                  <div key={i} className="border rounded-lg p-4 bg-white">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="font-semibold text-lg text-gray-900">
                        {f.name}
                      </h4>
                      <Badge className="bg-slate-100 text-gray-800 border">
                        Label
                      </Badge>
                    </div>
                    <div className="bg-slate-50 p-3 rounded mb-3">
                      <code className="text-sm font-mono text-slate-700 break-words">
                        {f.formula}
                      </code>
                    </div>
                    <p className="text-sm text-muted-foreground mb-3">
                      {f.description}
                    </p>
                    <div className="flex flex-wrap gap-3 text-sm">
                      <div className="flex items-center gap-2">
                        <Badge className="bg-emerald-600 text-white">Tốt</Badge>
                        <span className="font-medium">{f.goodThreshold}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge className="bg-amber-500 text-white">
                          Cảnh báo
                        </Badge>
                        <span className="font-medium">
                          {f.warningThreshold}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant="destructive">Kém</Badge>
                        <span className="font-medium">{f.poorThreshold}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="camels-scoring" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>🎯 Thang điểm CAMELS (1-5)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                {camelsScoring.map((c, idx) => (
                  <div key={idx} className="border rounded-lg p-4 bg-white">
                    <h4 className="font-semibold text-lg mb-2 text-gray-900">
                      {c.component}
                    </h4>
                    <p className="text-sm text-muted-foreground mb-3">
                      <strong>Chỉ số:</strong> {c.indicator} — {c.description}
                    </p>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
                      {Object.entries(c.scoring).map(([score, desc]) => {
                        const scoreNum = parseInt(score, 10);
                        const labelColor =
                          scoreNum <= 2
                            ? "text-emerald-700"
                            : scoreNum <= 3
                            ? "text-yellow-700"
                            : "text-red-700";
                        return (
                          <div
                            key={score}
                            className="p-3 rounded border bg-white text-center"
                          >
                            <div
                              className={`font-bold text-2xl mb-1 ${labelColor}`}
                            >
                              {score}
                            </div>
                            <div className="text-xs leading-tight text-gray-700">
                              {desc}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="overall-rating" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>🏆 Xếp hạng CAMELS</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {overallRating.map((r, i) => (
                  <div
                    key={i}
                    className="border rounded-lg p-4 bg-white flex items-center justify-between"
                  >
                    <div>
                      <div className="flex items-center gap-3 mb-1">
                        <Badge
                          className={`px-3 py-1 font-semibold ${r.color} bg-transparent border-2 border-current`}
                        >
                          {r.grade}
                        </Badge>
                        <div className="font-semibold text-gray-900">
                          Điểm: {r.scoreRange}
                        </div>
                      </div>
                      <div className="text-sm text-muted-foreground">
                        {r.description}
                      </div>
                    </div>
                    <div className={`text-2xl font-bold ${r.color}`}>
                      {r.grade.replace("Loại ", "")}
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-4 text-sm text-muted-foreground">
                Ghi chú: Điểm càng thấp càng tốt. Điểm CAMELS trung bình = (C +
                A + M + E + L + S) / 6
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
