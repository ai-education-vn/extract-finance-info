import { ExtractionResult } from "@/types/camel";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface CamelResultsProps {
  result: ExtractionResult;
}

export function CamelResults({ result }: CamelResultsProps) {
  const formatNumber = (value: number) => {
    return new Intl.NumberFormat("vi-VN").format(value);
  };

  const formatPercentage = (value: number) => {
    return `${value.toFixed(2)}%`;
  };

  const getRatioStatus = (ratio: string, value: number) => {
    // Define thresholds for different ratios
    const thresholds: Record<string, { good: number; warning: number }> = {
      NPL_Ratio: { good: 3, warning: 5 },
      ROA: { good: 1, warning: 0.5 },
      ROE: { good: 10, warning: 5 },
      LDR: { good: 85, warning: 100 },
      CAR_Estimate: { good: 12, warning: 8 },
    };

    const threshold = thresholds[ratio];
    if (!threshold) return "secondary";

    if (ratio === "NPL_Ratio" || ratio === "LDR") {
      // Lower is better for NPL_Ratio, optimal range for LDR
      if (value <= threshold.good) return "secondary";
      if (value <= threshold.warning) return "default";
      return "destructive";
    } else {
      // Higher is better for ROA, ROE, CAR
      if (value >= threshold.good) return "secondary";
      if (value >= threshold.warning) return "default";
      return "destructive";
    }
  };

  return (
    <div className="space-y-6">
      {/* CAMELS Ratios Overview */}
      <div>
        <h3 className="text-lg font-semibold mb-4">CAMELS Ratios</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {Object.entries(result.camel_ratios).map(([key, value]) => (
            <Card key={key}>
              <CardContent className="p-4">
                <div className="text-center">
                  <p className="text-sm text-muted-foreground mb-1">
                    {key.replace("_", " ")}
                  </p>
                  <p className="text-2xl font-bold mb-2">
                    {key.includes("Ratio") ||
                    key.includes("ROA") ||
                    key.includes("ROE") ||
                    key.includes("CAR")
                      ? formatPercentage(value)
                      : formatNumber(value)}
                  </p>
                  <Badge variant={getRatioStatus(key, value)}>
                    {getRatioStatus(key, value) === "secondary"
                      ? "Good"
                      : getRatioStatus(key, value) === "default"
                      ? "Warning"
                      : "Poor"}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* Detailed Financial Data */}
      <Tabs defaultValue="balance-sheet">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="balance-sheet">Balance Sheet</TabsTrigger>
          <TabsTrigger value="liquidity">Liquidity</TabsTrigger>
          <TabsTrigger value="income">Income Statement</TabsTrigger>
          <TabsTrigger value="credit-risk">Credit Risk</TabsTrigger>
        </TabsList>

        <TabsContent value="balance-sheet" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Balance Sheet Items (BCTC Cơ bản)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries(result.extracted_data.BCTC_COBAN).map(
                  ([key, value]) => (
                    <div key={key} className="flex justify-between">
                      <span className="text-sm">{key.replace(/_/g, " ")}</span>
                      <span className="font-mono">{formatNumber(value)}</span>
                    </div>
                  )
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="liquidity" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Liquidity Items (Thanh khoản)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries(result.extracted_data.THANH_KHOAN).map(
                  ([key, value]) => (
                    <div key={key} className="flex justify-between">
                      <span className="text-sm">{key.replace(/_/g, " ")}</span>
                      <span className="font-mono">{formatNumber(value)}</span>
                    </div>
                  )
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="income" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Income Statement (Kết quả kinh doanh)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries(result.extracted_data.KET_QUA_KD).map(
                  ([key, value]) => (
                    <div key={key} className="flex justify-between">
                      <span className="text-sm">{key.replace(/_/g, " ")}</span>
                      <span className="font-mono">{formatNumber(value)}</span>
                    </div>
                  )
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="credit-risk" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Credit Risk (Nợ xấu)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries(result.extracted_data.NO_XAU).map(
                  ([key, value]) => (
                    <div key={key} className="flex justify-between">
                      <span className="text-sm">{key.replace(/_/g, " ")}</span>
                      <span className="font-mono">{formatNumber(value)}</span>
                    </div>
                  )
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Processing Info */}
      <Card>
        <CardHeader>
          <CardTitle>Processing Information</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span>Document ID:</span>
              <span className="font-mono text-sm">{result.document_id}</span>
            </div>
            <div className="flex justify-between">
              <span>Processing Time:</span>
              <span>{result.processing_time.toFixed(2)} seconds</span>
            </div>
            <div className="flex justify-between">
              <span>Status:</span>
              <Badge variant="secondary">{result.status}</Badge>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
