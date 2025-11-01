export const formatFinancialNumber = (value: number | undefined | null) => {
    if (value == null) return "0";
    return new Intl.NumberFormat("vi-VN", {
        maximumFractionDigits: 0,
        minimumFractionDigits: 0,
    }).format(Number(value));
};

export const formatPercentage = (value: number) => `${value.toFixed(2)}%`;

export const getRatioStatus = (ratio: string, value: number) => {
    const thresholds: Record<string, { good: number; warning: number }> = {
        NPL_Ratio: { good: 3, warning: 5 },
        ROA: { good: 1, warning: 0.5 },
        ROE: { good: 10, warning: 5 },
        LDR: { good: 85, warning: 100 },
        CAR_Estimate: { good: 12, warning: 8 },
        LLCR: { good: 100, warning: 80 },
        PD: { good: 3, warning: 7 },
        LGD: { good: 30, warning: 50 },
        EAD: { good: 70, warning: 85 },
        Recovery_Rate: { good: 50, warning: 30 },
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
        // Ratios where higher is better
        if (value >= threshold.good) return "secondary";
        if (value >= threshold.warning) return "default";
        return "destructive";
    }
};

export const getCamelLabel = (ratio: string) => {
    const labels: Record<string, string> = {
        NPL_Ratio: "Tỷ lệ nợ xấu (NPL)",
        LLCR: "Khả năng bù đắp tổn thất",
        ROA: "Tỷ suất lợi nhuận/Tài sản (ROA)",
        ROE: "Tỷ suất lợi nhuận/Vốn chủ sở hữu (ROE)",
        LDR: "Tỷ lệ cho vay/Huy động (LDR)",
        CAR_Estimate: "Tỷ lệ an toàn vốn (CAR)",
        PD: "Xác suất vỡ nợ (PD)",
        LGD: "Tỷ lệ tổn thất khi vỡ nợ (LGD)",
        EAD: "Giá trị rủi ro khi vỡ nợ (EAD)",
        Recovery_Rate: "Tỷ lệ thu hồi (Recovery Rate)",
    };
    return labels[ratio] || ratio.replace(/_/g, " ");
};

export const getFinancialLabel = (key: string) => {
    const labels: Record<string, string> = {
        tong_tai_san: "Tổng tài sản",
        cho_vay_kh: "Cho vay khách hàng",
        du_phong_rrtc: "Dự phòng rủi ro tín dụng",
        tien_gui_kh: "Tiền gửi của khách hàng",
        vcs_huu: "Vốn chủ sở hữu",
        tm_vang_bac: "Tiền mặt, vàng bạc",
        tg_nhnn: "Tiền gửi tại NHNN",
        ck_kinh_doanh: "Chứng khoán kinh doanh",
        chung_khoan_dau_tu: "Chứng khoán đầu tư",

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

        von_dieu_le: "Vốn điều lệ",
        cac_quy_du_tru: "Các quỹ dự trữ",
        loi_nhuan_chua_phan_phoi: "Lợi nhuận chưa phân phối",
        von_khac: "Vốn khác",
  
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

        bao_lanh_khac: "Bảo lãnh khác (RWA)"
    };
    return labels[key] || key.replace(/_/g, " ");
};