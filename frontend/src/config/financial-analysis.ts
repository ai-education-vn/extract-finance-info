export interface AnalysisConfig {
    key: string;
    label: string;
    description: string;
    ratios: RatioConfig[];
    dataSections: DataSectionConfig[];
}

export interface RatioConfig {
    key: string;
    label: string;
    unit: '%' | 'times' | 'million_vnd' | 'number';
    thresholds?: {
        good: number;
        warning: number;
        isInverse?: boolean; // For ratios where lower is better (like NPL)
    };
    description?: string;
}

export interface DataSectionConfig {
    key: string;
    label: string;
    fields: FieldConfig[];
}

export interface FieldConfig {
    key: string;
    label: string;
    unit?: string;
}

// CAMEL Configuration
export const CAMEL_CONFIG: AnalysisConfig = {
    key: 'camel',
    label: 'Phân tích CAMEL',
    description: 'Hệ thống đánh giá an toàn ngân hàng theo chuẩn quốc tế',
    ratios: [
        {
            key: 'NPL_Ratio',
            label: 'Tỷ lệ nợ xấu (NPL)',
            unit: '%',
            thresholds: { good: 3, warning: 5, isInverse: true },
            description: 'Tỷ lệ nợ xấu so với tổng dư nợ'
        },
        {
            key: 'LLCR',
            label: 'Khả năng bù đắp tổn thất',
            unit: 'times',
            thresholds: { good: 100, warning: 80 },
            description: 'Tỷ lệ dự phòng so với nợ xấu'
        },
        {
            key: 'ROA',
            label: 'Tỷ suất sinh lời trên tài sản (ROA)',
            unit: '%',
            thresholds: { good: 1, warning: 0.5 },
            description: 'Hiệu quả sử dụng tài sản'
        },
        {
            key: 'ROE',
            label: 'Tỷ suất sinh lời trên vốn chủ sở hữu (ROE)',
            unit: '%',
            thresholds: { good: 10, warning: 5 },
            description: 'Hiệu quả sử dụng vốn chủ sở hữu'
        },
        {
            key: 'LDR',
            label: 'Tỷ lệ cho vay/Huy động (LDR)',
            unit: '%',
            thresholds: { good: 85, warning: 100, isInverse: true },
            description: 'Tỷ lệ cho vay so với tiền gửi'
        },
        {
            key: 'CAR_Estimate',
            label: 'Tỷ lệ an toàn vốn (CAR)',
            unit: '%',
            thresholds: { good: 12, warning: 8 },
            description: 'Tỷ lệ vốn tự có so với tài sản có rủi ro'
        }
    ],
    dataSections: [
        {
            key: 'BCTC_COBAN',
            label: 'Bảng Cân đối Kế toán',
            fields: [
                { key: 'tong_tai_san', label: 'Tổng tài sản' },
                { key: 'cho_vay_kh', label: 'Cho vay khách hàng' },
                { key: 'du_phong_rrtc', label: 'Dự phòng rủi ro tín dụng' },
                { key: 'tien_gui_kh', label: 'Tiền gửi của khách hàng' },
                { key: 'vcs_huu', label: 'Vốn chủ sở hữu' }
            ]
        },
        {
            key: 'THANH_KHOAN',
            label: 'Thanh khoản',
            fields: [
                { key: 'tm_vang_bac', label: 'Tiền mặt, vàng bạc' },
                { key: 'tg_nhnn', label: 'Tiền gửi tại NHNN' },
                { key: 'ck_kinh_doanh', label: 'Chứng khoán kinh doanh' }
            ]
        },
        {
            key: 'KET_QUA_KD',
            label: 'Kết quả Kinh doanh',
            fields: [
                { key: 'thu_nhap_lai', label: 'Thu nhập lãi' },
                { key: 'chi_phi_lai', label: 'Chi phí lãi' },
                { key: 'lai_thuan_dv', label: 'Lãi thuần từ dịch vụ' },
                { key: 'lai_thuan_ngoai_hoi', label: 'Lãi thuần ngoại hối' },
                { key: 'chi_phi_hoat_dong', label: 'Chi phí hoạt động' },
                { key: 'chi_phi_du_phong_rrtc', label: 'Chi phí dự phòng rủi ro tín dụng' },
                { key: 'ln_truoc_thue', label: 'Lợi nhuận trước thuế' },
                { key: 'ln_sau_thue', label: 'Lợi nhuận sau thuế' }
            ]
        },
        {
            key: 'NO_XAU',
            label: 'Nợ xấu và Rủi ro Tín dụng',
            fields: [
                { key: 'no_duoi_tieu_chuan', label: 'Nợ dưới tiêu chuẩn' },
                { key: 'no_nghi_ngo', label: 'Nợ nghi ngờ' },
                { key: 'no_mat_von', label: 'Nợ có khả năng mất vốn' }
            ]
        }
    ]
};

// Basel II Configuration
export const BASEL_II_CONFIG: AnalysisConfig = {
    key: 'basel_ii',
    label: 'Phân tích Basel II',
    description: 'Khung quản lý rủi ro theo chuẩn Basel II',
    ratios: [
        {
            key: 'CAR',
            label: 'Tỷ lệ an toàn vốn (CAR)',
            unit: '%',
            thresholds: { good: 12, warning: 8 },
            description: 'Tỷ lệ vốn tự có so với tài sản có rủi ro'
        },
        {
            key: 'Tier1_Ratio',
            label: 'Tỷ lệ vốn Tier 1',
            unit: '%',
            thresholds: { good: 8, warning: 6 },
            description: 'Tỷ lệ vốn cấp 1 so với tài sản có rủi ro'
        },
        {
            key: 'Operational_Risk_Capital',
            label: 'Vốn cho rủi ro hoạt động',
            unit: 'million_vnd',
            description: 'Vốn yêu cầu để đối phó với rủi ro hoạt động'
        }
    ],
    dataSections: [
        {
            key: 'OFF_BALANCE_SHEET',
            label: 'Tài sản Ngoại bảng',
            fields: [
                { key: 'guarantees_issued', label: 'Bảo lãnh phát hành' },
                { key: 'letters_of_credit', label: 'Thư tín dụng' },
                { key: 'other_guarantees', label: 'Bảo lãnh khác' },
                { key: 'other_commitments', label: 'Cam kết khác' },
                { key: 'fx_commitments', label: 'Cam kết ngoại hối' },
                { key: 'derivatives', label: 'Công cụ phái sinh' }
            ]
        },
        {
            key: 'CAPITAL_STRUCTURE',
            label: 'Cơ cấu Vốn',
            fields: [
                { key: 'charter_capital', label: 'Vốn điều lệ' },
                { key: 'share_premium', label: 'Thặng dư vốn cổ phần' },
                { key: 'reserves', label: 'Quỹ dự trữ' },
                { key: 'retained_earnings', label: 'Lợi nhuận chưa phân phối' },
                { key: 'minority_interest', label: 'Lợi ích cổ đông thiểu số' }
            ]
        },
        {
            key: 'CREDIT_RISK',
            label: 'Quản lý Rủi ro Tín dụng',
            fields: [
                { key: 'loans_by_risk_grade', label: 'Cho vay theo phân hạng rủi ro' },
                { key: 'written_off_loans', label: 'Nợ đã xóa' },
                { key: 'recoveries', label: 'Thu hồi nợ' },
                { key: 'specific_provisions', label: 'Dự phòng cụ thể' },
                { key: 'general_provisions', label: 'Dự phòng chung' }
            ]
        },
        {
            key: 'MARKET_RISK',
            label: 'Rủi ro Thị trường',
            fields: [
                { key: 'trading_securities', label: 'Chứng khoán kinh doanh' },
                { key: 'fx_trading', label: 'Kinh doanh ngoại hối' },
                { key: 'derivatives_trading', label: 'Kinh doanh phái sinh' },
                { key: 'held_to_maturity', label: 'Nắm giữ đến ngày đáo hạn' }
            ]
        },
        {
            key: 'RISK_WEIGHTED_ASSETS',
            label: 'Tài sản có Rủi ro',
            fields: [
                { key: 'sovereign_exposure', label: 'Rủi ro chính phủ' },
                { key: 'bank_exposure', label: 'Rủi ro ngân hàng' },
                { key: 'corporate_exposure', label: 'Rủi ro doanh nghiệp' },
                { key: 'retail_exposure', label: 'Rủi ro bán lẻ' },
                { key: 'real_estate_exposure', label: 'Rủi ro bất động sản' },
                { key: 'other_investments', label: 'Đầu tư khác' }
            ]
        }
    ]
};

// Analysis registry for easy extension
export const ANALYSIS_CONFIGS = {
    camel: CAMEL_CONFIG,
    basel_ii: BASEL_II_CONFIG
};

// Helper functions
export function getAnalysisConfig(type: string): AnalysisConfig | undefined {
    return ANALYSIS_CONFIGS[type as keyof typeof ANALYSIS_CONFIGS];
}

export function getAllAnalysisTypes(): string[] {
    return Object.keys(ANALYSIS_CONFIGS);
}