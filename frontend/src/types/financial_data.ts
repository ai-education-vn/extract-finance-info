export interface CamelRatios {
    NPL_Ratio: number;
    LLCR: number;
    ROA: number;
    ROE: number;
    LDR: number;
    CAR_Estimate: number;
}

export interface BaselIIRatios {
    CAR: number;
    Tier1_Ratio: number;
    Operational_Risk_Capital: number;
}

export interface CreditRating {
    grade: "Loại 1" | "Loại 2" | "Loại 3" | "Loại 4" | "Loại 5" | "N/A";
    score: number;
    description: string;
    camels_breakdown?: {
        C_Capital: number;
        A_Asset: number;
        M_Management: number;
        E_Earnings: number;
        L_Liquidity: number;
        S_Sensitivity: number;
    };
    details: {
        ROA: number;
        ROE: number;
        NIM: number;
        CAR: number;
        NPL: number;
        LDR: number;
    };
}

export interface Metadata {
    merged_files?: string[];
    merge_date?: string;
    current_year?: number;
    previous_year?: number;
    analysis_types?: string[];
    includes_camel?: boolean;
    includes_basel_ii?: boolean;
    data_quality_scores?: {
        camel?: number;
        basel_ii?: number;
    };
    basel_ii_ratios?: BaselIIRatios;
    credit_rating?: CreditRating;  // ✅ THÊM MỚI
}

// Basel II specific data structures
export interface OffBalanceSheetData {
    [key: string]: number | null | undefined;
    guarantees_issued_current: number;
    guarantees_issued_previous: number;
    letters_of_credit_current: number;
    letters_of_credit_previous: number;
    other_guarantees_current: number;
    other_guarantees_previous: number;
    other_commitments_current: number;
    other_commitments_previous: number;
    fx_commitments_current: number;
    fx_commitments_previous: number;
    derivatives_current: number;
    derivatives_previous: number;
}

export interface CapitalStructureData {
    [key: string]: number | null | undefined;
    charter_capital_current: number;
    charter_capital_previous: number;
    share_premium_current: number;
    share_premium_previous: number;
    reserves_current: number;
    reserves_previous: number;
    retained_earnings_current: number;
    retained_earnings_previous: number;
    minority_interest_current: number;
    minority_interest_previous: number;
}

export interface CreditRiskData {
    [key: string]: number | null | undefined;
    loans_by_risk_grade_current: number;
    loans_by_risk_grade_previous: number;
    written_off_loans_current: number;
    written_off_loans_previous: number;
    recoveries_current: number;
    recoveries_previous: number;
    specific_provisions_current: number;
    specific_provisions_previous: number;
    general_provisions_current: number;
    general_provisions_previous: number;
}

export interface MarketRiskData {
    [key: string]: number | null | undefined;
    trading_securities_current: number;
    trading_securities_previous: number;
    fx_trading_current: number;
    fx_trading_previous: number;
    derivatives_trading_current: number;
    derivatives_trading_previous: number;
    held_to_maturity_current: number;
    held_to_maturity_previous: number;
}

export interface RiskWeightedAssetsData {
    [key: string]: number | null | undefined;
    sovereign_exposure_current: number;
    sovereign_exposure_previous: number;
    bank_exposure_current: number;
    bank_exposure_previous: number;
    corporate_exposure_current: number;
    corporate_exposure_previous: number;
    retail_exposure_current: number;
    retail_exposure_previous: number;
    real_estate_exposure_current: number;
    real_estate_exposure_previous: number;
    other_investments_current: number;
    other_investments_previous: number;
}

export interface FinancialData {
    metadata?: Metadata;
    BCTC_COBAN: {
        tong_tai_san_current: number;
        tong_tai_san_previous: number;
        cho_vay_kh_current: number;
        cho_vay_kh_previous: number;
        du_phong_rrtc_current: number;
        du_phong_rrtc_previous: number;
        tien_gui_kh_current: number;
        tien_gui_kh_previous: number;
        vcs_huu_current: number;
        vcs_huu_previous: number;
    };
    THANH_KHOAN: {
        tm_vang_bac_current: number;
        tm_vang_bac_previous: number;
        tg_nhnn_current: number;
        tg_nhnn_previous: number;
        ck_kinh_doanh_current: number;
        ck_kinh_doanh_previous: number;
    };
    KET_QUA_KD: {
        thu_nhap_lai_current: number;
        thu_nhap_lai_previous: number;
        chi_phi_lai_current: number;
        chi_phi_lai_previous: number;
        lai_thuan_dv_current: number;
        lai_thuan_dv_previous: number;
        lai_thuan_ngoai_hoi_current: number;
        lai_thuan_ngoai_hoi_previous: number;
        chi_phi_hoat_dong_current: number;
        chi_phi_hoat_dong_previous: number;
        chi_phi_du_phong_rrtc_current: number;
        chi_phi_du_phong_rrtc_previous: number;
        ln_truoc_thue_current: number;
        ln_truoc_thue_previous: number;
        ln_sau_thue_current: number;
        ln_sau_thue_previous: number;
    };
    NO_XAU: {
        no_duoi_tieu_chuan_current: number;
        no_duoi_tieu_chuan_previous: number;
        no_nghi_ngo_current: number;
        no_nghi_ngo_previous: number;
        no_mat_von_current: number;
        no_mat_von_previous: number;
    };
    // Basel II data sections
    OFF_BALANCE_SHEET?: OffBalanceSheetData;
    CAPITAL_STRUCTURE?: CapitalStructureData;
    CREDIT_RISK?: CreditRiskData;
    MARKET_RISK?: MarketRiskData;
    RISK_WEIGHTED_ASSETS?: RiskWeightedAssetsData;
    // Calculated ratios
    CAMEL_RATIOS?: CamelRatios;
    BASEL_II_RATIOS?: BaselIIRatios;
}

export interface ExtractionResult {
    document_id: string;
    status: string;
    analysis_types?: string[];
    camel_ratios?: CamelRatios;
    basel_ii_ratios?: BaselIIRatios;
    credit_rating?: CreditRating;  // ✅ THÊM MỚI
    extracted_data: FinancialData;
    processing_time: number;
    data_quality_scores?: {
        camel?: number;
        basel_ii?: number;
    };
    CREDIT_RATING?: CreditRating;  // ✅ THÊM MỚI (cho backward compatibility)
    metadata?: Metadata;
}