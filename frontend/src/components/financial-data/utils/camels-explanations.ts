export const getCamelsComponentExplanation = (component: string, score: number) => {
    const explanations: Record<string, Record<number, string>> = {
        C_Capital: {
            1: "Vốn rất mạnh: ROA ≥ 1.5%, ngân hàng có khả năng sinh lời từ tài sản rất tốt",
            2: "Vốn tốt: ROA 1.0-1.5%, hiệu quả sử dụng tài sản ở mức tốt",
            3: "Vốn trung bình: ROA 0.5-1.0%, cần cải thiện hiệu quả đầu tư",
            4: "Vốn yếu: ROA 0.2-0.5%, hiệu quả sử dụng tài sản thấp",
            5: "Vốn rất yếu: ROA < 0.2%, ngân hàng gặp khó khăn trong việc sinh lời từ tài sản",
        },
        A_Asset: {
            1: "Chất lượng tài sản rất tốt: NPL < 2%, rủi ro tín dụng rất thấp",
            2: "Chất lượng tài sản tốt: NPL 2-3%, rủi ro tín dụng được kiểm soát tốt",
            3: "Chất lượng tài sản trung bình: NPL 3-5%, cần theo dõi chặt chẽ",
            4: "Chất lượng tài sản yếu: NPL 5-8%, rủi ro tín dụng cao",
            5: "Chất lượng tài sản rất yếu: NPL > 8%, rủi ro tín dụng rất cao",
        },
        M_Management: {
            1: "Quản lý rất hiệu quả: ROE > 18%, tạo ra lợi nhuận cao cho cổ đông",
            2: "Quản lý tốt: ROE 12-18%, hiệu quả hoạt động ở mức tốt",
            3: "Quản lý trung bình: ROE 8-12%, cần cải thiện hiệu quả",
            4: "Quản lý yếu: ROE 5-8%, hiệu quả hoạt động thấp",
            5: "Quản lý rất yếu: ROE < 5%, ngân hàng gặp khó khăn trong việc tạo ra lợi nhuận",
        },
        E_Earnings: {
            1: "Thu nhập rất tốt: NIM ≥ 4%, biên lãi suất rất cao",
            2: "Thu nhập tốt: NIM 3-4%, biên lãi suất ở mức tốt",
            3: "Thu nhập trung bình: NIM 2-3%, cần cải thiện hiệu quả lãi suất",
            4: "Thu nhập yếu: NIM 1-2%, biên lãi suất thấp",
            5: "Thu nhập rất yếu: NIM < 1%, ngân hàng gặp khó khăn trong việc tạo ra thu nhập lãi",
        },
        L_Liquidity: {
            1: "Thanh khoản rất tốt: LDR 70-90%, cân bằng tối ưu giữa cho vay và huy động",
            2: "Thanh khoản tốt: LDR 60-70% hoặc 90-100%, mức độ cân bằng tương đối tốt",
            3: "Thanh khoản trung bình: LDR 50-60% hoặc 100-110%, cần theo dõi",
            4: "Thanh khoản yếu: LDR 40-50% hoặc 110-120%, có rủi ro thanh khoản",
            5: "Thanh khoản rất yếu: LDR < 40% hoặc > 120%, rủi ro thanh khoản cao",
        },
        S_Sensitivity: {
            1: "Rất ít nhạy cảm với rủi ro: CAR ≥ 12%, đệm vốn rất mạnh",
            2: "Ít nhạy cảm với rủi ro: CAR 10-12%, đệm vốn tốt",
            3: "Nhạy cảm trung bình: CAR 8-10%, đệm vốn ở mức an toàn tối thiểu",
            4: "Nhạy cảm cao với rủi ro: CAR 6-8%, đệm vốn yếu",
            5: "Rất nhạy cảm với rủi ro: CAR < 6%, đệm vốn không đủ, rủi ro cao",
        },
    };

    return explanations[component]?.[score] || "Không có thông tin";
};

export const getCamelsOverallExplanation = (grade: string, score: number) => {
    const explanations: Record<string, string> = {
        "Loại 1": `Điểm CAMELS: ${score}/5 - Ngân hàng hoạt động rất hiệu quả với rủi ro thấp. Tất cả các chỉ số đều ở mức tốt, không cần can thiệp đặc biệt.`,
        "Loại 2": `Điểm CAMELS: ${score}/5 - Ngân hàng hoạt động ổn định nhưng có một số điểm cần cải thiện. Cần theo dõi thường xuyên.`,
        "Loại 3": `Điểm CAMELS: ${score}/5 - Ngân hàng có một số vấn đề cần theo dõi chặt chẽ. Có thể có rủi ro tiềm ẩn cần được giải quyết.`,
        "Loại 4": `Điểm CAMELS: ${score}/5 - Ngân hàng có vấn đề nghiêm trọng cần biện pháp khắc phục ngay. Rủi ro cao.`,
        "Loại 5": `Điểm CAMELS: ${score}/5 - Ngân hàng có rủi ro rất cao, cần can thiệp khẩn cấp. Có thể ảnh hưởng đến sự tồn tại của ngân hàng.`,
    };

    return explanations[grade] || "Không có thông tin xếp hạng";
};