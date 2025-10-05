export interface CamelRatios {
    NPL_Ratio: number;
    LLCR: number;
    ROA: number;
    ROE: number;
    LDR: number;
    CAR_Estimate: number;
}
export interface Metadata {
    merged_files?: string[];
    merge_date?: string;
    current_year?: number;
    previous_year?: number;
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
}

export interface ExtractionResult {
    document_id: string;
    status: string;
    camel_ratios: CamelRatios;
    extracted_data: FinancialData;
    processing_time: number;
}