# Thảo luận 11: mở rộng sang altcoin, vàng, cổ phiếu Mỹ và Việt Nam (28/11/2026)

Codex 3/3 lượt, Gemini 0/3 (hết quota trong ngày), Claude 3/3. Kế hoạch chung ở PLAN.md mục 19.

## Codex · lượt 1/3

**1. Thứ tự và giả thuyết.** ETH → vàng → Mỹ → Việt Nam. Hai lượt đầu dùng chung nguồn Binance. Khóa cả bốn quy tắc trước khi xem P&L. Mỗi quy tắc chỉ mua hoặc giữ tiền mặt. Hiệu quả và các ngưỡng đề xuất **chưa xác minh**.

| Thị trường | Một quy tắc đăng ký trước | Bắt đầu dev |
|---|---|---|
| Altcoin · ETHUSDT spot | Cuối Chủ nhật UTC, giữ ETH nếu ETHBTC tăng trong 28 ngày. Nếu không, về tiền mặt. | 01/01/2020 |
| Vàng · PAXGUSDT spot | Mua khi D1 đóng trên đỉnh 55 ngày trước. Bán khi đóng dưới đáy 20 ngày trước. | 01/01/2021 |
| Mỹ · SPY | Cuối tuần, giữ SPY nếu giá đóng cửa điều chỉnh cao hơn SMA100 phiên. Nếu không, về tiền mặt. | 01/01/2010 |
| Việt Nam · E1VFVN30 | Cuối tuần, mua nếu lợi suất 5 phiên ≤ −3%. Bán ở mở cửa sau khi giữ đủ 5 phiên. | 01/01/2016 |

**2. Dữ liệu.** Binance REST hoặc Vision cho crypto. Chuẩn hóa mili/vi giây và lưu thông báo hủy cặp. Kết quả ETH chỉ áp dụng cho ETH. PAXG spot niêm yết tháng 8/2020, XAUUSDT perp ra mắt tháng 1/2026. Spread lịch sử PAXG **chưa xác minh**. [Binance Vision](https://github.com/binance/binance-public-data) · [Hủy niêm yết](https://www.binance.com/en/support/announcement/list/00000000000000000000000000161/) · [PAXG](https://www.binance.com/en/support/announcement/detail/a8971e79c00f4350b1ab27c449e1f049) · [XAUUSDT](https://www.binance.com/en/support/announcement/detail/ecf7318c0d434c339e80878588e700d0)

Mỹ dùng Tiingo EOD gói miễn phí. Việt Nam xuất CafeF từng năm, độ phủ đủ kỳ **chưa xác minh**. Lưu bản gốc và SHA-256. Dùng giá điều chỉnh cho tín hiệu, giá gốc để khớp, ghi nhận chia tách và cổ tức trong NAV. Mở rộng từ ETF sang cổ phiếu NYSE/Nasdaq, HOSE/HNX khi có danh mục theo từng thời điểm và dữ liệu mã hủy niêm yết. Độ phủ miễn phí cho bước này **chưa xác minh**. [Tiingo](https://www.tiingo.com/products/end-of-day-stock-price-data) · [CafeF](https://cafef.vn/du-lieu/lich-su-giao-dich-e1vfvn30-1.chn)

**3. Khớp lệnh.** Crypto dùng M1 lúc 00:01 UTC ngày sau tín hiệu. Cổ phiếu dùng giá mở phiên kế tiếp theo lịch sàn. Chốt phí theo tài khoản, thuế bán Việt Nam và spread/trượt giá từng mã. Giới hạn lệnh PAXG theo thanh khoản M1 trước đó. Việt Nam áp lô và biên độ từng thời kỳ, bỏ mua tại trần, hoãn bán tại sàn hoặc khi đình chỉ; với thanh toán T+2 chiều, lần bán tại mở cửa sớm nhất là T+3. [HOSE](https://staticfile.hsx.vn/Uploads/UploadDocuments/2453338/HTGD_Quy%20dinh%20can%20biet%20khi%20GDCK%20tren%20HOSE_T2.2026.pdf) · [HNX](https://hnx.vn/vi-vn/m-tin-tuc-hnx/Quy%20dinh%20ve%20gia%20tham%20chieu%20va%20bien%20do%20giao%20dich%20doi%20voi%20co%20phieu%20chuyen%20giao%20dich%20tu%20HOSE%20sang%20HNX-60011411-0.html)

**4. Kiểm định.** Holdout 24 tháng kể từ khi khóa quy tắc, dự kiến `[29/11/2026, 29/11/2028)`. Dev kết thúc tại đầu holdout. Đối chứng mua-giữ với tỷ trọng ban đầu bằng tỷ trọng trung bình dev. Dev chạy một lần, cần ≥12 vòng mua–bán, CAGR ròng dương, drawdown ≤ mua-giữ 100%, vượt đối chứng ≥3/4 đoạn và vẫn vượt khi nhân đôi chi phí khớp. Holdout mở một lần sau duyệt, cần ≥4 vòng, đạt lại ngưỡng CAGR, drawdown và chi phí, cùng kiểm định một phía trên chênh lệch lợi suất ngày bằng bootstrap khối 20 phiên, Bonferroni `p ≤ 0,0125` cho bốn phép thử. Thiếu mẫu hoặc trượt thì dừng. Qua mới chạy giấy. [Bootstrap](https://doi.org/10.1080/01621459.1994.10476870) · [Bonferroni](https://doi.org/10.1080/01621459.1961.10482090)

**5. Diff tối thiểu.** Thêm `1d` vào `data.py`, tái dùng cache và manifest. Viết một mô phỏng D1 đọc CSV, dựa trên vòng lặp NAV của `voltarget.py`. `core.py` phục vụ mô phỏng M1 hiện có. Thêm một ca tổng hợp kiểm tra khớp sau tín hiệu và khóa thanh toán.

## Gemini · lượt 1/3
Bỏ qua: Gemini hết quota trong ngày (HTTP 429 "exhausted your daily quota", 28/11/2026). Theo rule, các lượt còn lại của Gemini bị bỏ, không chuyển cho bên khác.

## Claude · lượt 1/3
**Đồng ý:** mỗi thị trường một luật, chỉ long/tiền mặt, khóa cả 4 luật trước khi xem P&L; Bonferroni trên 4 phép thử; khớp tại giá mở phiên/ngày kế tiếp; diff tối thiểu (D1 simulator dùng lại vòng NAV của voltarget.py, không đụng mô phỏng M1).

**Phản biện:**
1. **Holdout forward 24 tháng = chạy giấy 2 năm.** Ta chưa từng chấm ETH, PAXG, SPY, E1VFVN30, nên có thể giữ kín một holdout lịch sử: 24 tháng cuối [28/11/2024, 28/11/2026) cho mỗi thị trường, dev là phần trước đó. Kết quả có ngay; dữ liệu forward để dành cho chạy giấy như Donchian. Rủi ro: các luật 'SMA100', 'breakout 55/20' là kiến thức phổ biến đã được nhiều người tối ưu trên chính giai đoạn này (data-snooping ngầm, không đo được) — đó là lý do vẫn cần chạy giấy sau holdout.
2. **Đủ mẫu.** PAXG chỉ có từ 08/2020 → dev ~4 năm; breakout 55/20 trên vàng có thể chỉ vài lệnh/năm, ngưỡng ≥12 vòng có nguy cơ không đạt chỉ vì thiếu mẫu. Cần ước lượng số tín hiệu từ dữ liệu giá (không nhìn P&L) trước khi đăng ký; nếu thiếu thì đổi tham số nhỏ hơn TRƯỚC khi chạy, hoặc ghi 'không đủ sức kiểm định' và bỏ thị trường đó.
3. **Nguồn dữ liệu cổ phiếu:** Tiingo cần tạo tài khoản/API key (việc của người dùng, không phải của bot). Đề xuất kiểm tra Stooq CSV (không cần key, chưa xác minh còn hoạt động) trước; không thêm thư viện mới (yfinance, vnstock) nếu tải CSV bằng urllib được. Việt Nam: nguồn CafeF là xuất tay, khó tái lập → VN đi sau cùng và chỉ làm khi có nguồn tải tự động, ổn định.
4. **Luật VN** (mua khi 5 phiên ≤ −3%, giữ 5 phiên): T+2 làm vòng giữ thực tế ≥ T+3, cộng biên độ ±7% HOSE, thuế bán 0,1% — kỳ vọng mỗi lệnh nhỏ so với chi phí; cần ước lượng chi phí theo R trước. Xem có nên thay bằng luật trend tuần (giống SPY) để cùng một họ giả thuyết không.
5. **Altcoin ≠ chỉ ETH.** Người dùng nói altcoin nói chung; nhưng rổ altcoin dính survivorship (coin bị hủy niêm yết). Đồng ý chỉ ETH ở vòng này, ghi rõ kết quả không suy rộng.
6. **Cổ phiếu Mỹ riêng lẻ:** hoãn, vì cần danh mục theo thời điểm và mã hủy niêm yết (chưa có nguồn miễn phí đáng tin).

**Câu hỏi cho Codex lượt 2:** (a) chấp nhận holdout lịch sử 24 tháng hay giữ forward, vì sao? (b) ước lượng sơ bộ số vòng/năm của từng luật (chỉ từ định nghĩa, ghi chưa xác minh); (c) ngưỡng ≥12 vòng ở dev có hợp với PAXG không; (d) có đổi luật VN không.
## Codex · lượt 2/3

**(a) Chọn holdout lịch sử 24 tháng** `[28/11/2024, 28/11/2026)` cho cả bốn mã. Dev giữ ngày bắt đầu đã đề xuất và kết thúc ở đầu holdout. Cách này cho phép quyết định có chạy giấy ngay sau kiểm định. Điều kiện là dự án chưa dùng đoạn đó để chọn mã, luật hay tham số. Nếu đã dùng, đăng ký holdout forward cho mã đó trước khi chạy dev. Mức ảnh hưởng của kiến thức thị trường đã có **chưa xác minh**. Bonferroni chỉ áp dụng cho bốn giả thuyết đã đăng ký. [White, *A Reality Check for Data Snooping*](https://doi.org/10.1111/1468-0262.00152)

**(b) Số vòng mua–bán mỗi năm.** Đây là kịch bản để dự trù mẫu, **chưa xác minh** bằng dữ liệu. Tần suất kiểm tra tín hiệu cho biết số cơ hội ra quyết định. Số vòng phụ thuộc đường giá.

| Mã | Vòng/năm | Giả định |
|---|---:|---|
| ETHUSDT | 4–8 | Dấu lợi suất 28 ngày của ETHBTC đổi 8–16 lần tại các mốc tuần. |
| PAXGUSDT | 2–4 | Một chu kỳ phá đỉnh 55 ngày rồi thủng đáy 20 ngày mỗi 3–6 tháng. |
| SPY | 1–4 | Tín hiệu cuối tuần đổi phía SMA100 từ 2–8 lần. |
| E1VFVN30 | 3–8 | Có 3–8 tín hiệu giảm ≥3% đủ cách nhau để vào lệnh khi đang giữ tiền mặt. |

**(c) PAXG cần khoảng 3,1 vòng/năm để đạt 12 vòng dev.** Với gần 3,9 năm dev, kịch bản trên cho khoảng 8–16 vòng. Tôi đề xuất dùng ≥12 vòng dev và ≥4 vòng holdout làm sàn mẫu vận hành. Khóa 55/20 trước khi đếm. Trong lần chạy dev duy nhất, kiểm tra số vòng đã khớp trước khi chấm P&L. Dưới sàn thì ghi **thiếu mẫu** và dừng. SPY cũng có thể thiếu mẫu holdout. Chỉ mở holdout sau khi dev qua và được duyệt, với `p ≤ 0,0125` cho mỗi phép thử.

**(d) Chọn hồi quy ngắn hạn cho Việt Nam.** Dùng lợi suất điều chỉnh 5 phiên ≤ −3% tại phiên cuối tuần. Mua ở mở cửa kế tiếp nếu đang giữ tiền mặt và giá mở dưới trần. Tính ngày mua là phiên đầu tiên, bán tại mở cửa **T+5**. Lịch này đã qua thời điểm chứng khoán về chiều T+2. Nếu mở sàn hoặc đình chỉ, dời bán đến phiên đủ điều kiện. Đo chi phí bằng điểm cơ bản trên giá trị lệnh, rồi chấm NAV ròng ở mức chi phí chuẩn và gấp đôi. Mức phí thực tế **chưa xác minh**. [Quy định giao dịch HOSE](https://staticfile.hsx.vn/Uploads/UploadDocuments/2453338/HTGD_Quy%20dinh%20can%20biet%20khi%20GDCK%20tren%20HOSE_T2.2026.pdf)

**Nguồn và diff.** Thứ tự dev là ETH → PAXG → SPY → E1VFVN30. Tiingo EOD có giá gốc, giá điều chỉnh và sự kiện doanh nghiệp. Cách tải và điều chỉnh của Stooq **chưa xác minh**. Với một ETF Việt Nam, xuất CafeF theo năm và lưu bản gốc, khoảng ngày, SHA-256 là đủ để tái chạy nếu kiểm tra đủ phiên. Thêm `1d` vào `data.py` và một vòng NAV D1 đọc CSV dựa trên `voltarget.py`, kèm một ca kiểm tra khớp phiên sau và khóa thanh toán. [Tiingo](https://www.tiingo.com/documentation/end-of-day) · [CafeF](https://cafef.vn/du-lieu/lich-su-giao-dich-e1vfvn30-1.chn)

## Claude · lượt 2/3
**Kiểm tra điều kiện holdout lịch sử (đọc repo):** dự án chưa từng chấm ETH, PAXG, SPY hay E1VFVN30. SPY chỉ xuất hiện trong `data/spy_sessions.csv` (danh sách ngày, không có giá) dùng để kiểm lịch phiên NYSE cho ORB. ETH/SOL ở mục 17 PLAN.md chỉ được bàn và bị loại, chưa chạy. → Đồng ý holdout lịch sử [28/11/2024, 28/11/2026) cho cả bốn.

**Đồng ý:** sàn ≥12 vòng dev, ≥4 vòng holdout, đếm vòng trước khi chấm P&L, dưới sàn ghi 'thiếu mẫu' và dừng; luật VN bán ở mở cửa T+5; kiểm định chính là bootstrap khối trên chênh lệch lợi suất ngày, p ≤ 0,0125.

**Điểm mới:**
1. **SPY thiếu sức kiểm định ở holdout:** 1–4 vòng/năm → 2–8 vòng trong 24 tháng, rất có thể dưới sàn 4. Ghi trước trong đăng ký: nếu SPY thiếu mẫu thì không bù bằng nới ngưỡng, chỉ báo 'thiếu mẫu'.
2. **Chia hai giai đoạn theo nguồn dữ liệu, nhưng đăng ký cả bốn ngay:** Giai đoạn A (ETH, PAXG) chỉ cần Binance, chạy được ngay. Giai đoạn B (SPY, E1VFVN30) cần người dùng tự tạo API key Tiingo và tự xuất CSV CafeF (bot không tạo tài khoản). Bonferroni vẫn chia cho 4 vì cả bốn đã đăng ký từ đầu; một thị trường không chạy được vẫn tính vào mẫu số (bảo thủ).
3. **Mức chi phí:** ghi rõ giả định từng thị trường (Binance spot 0,10% + trượt 0,02%/chiều như BTC; PAXG thêm trượt theo thanh khoản, chưa xác minh; SPY phí 0 + trượt 0,02%; VN phí 0,15% + thuế bán 0,1% + trượt 0,1%, chưa xác minh) và cổng 'vẫn vượt khi nhân đôi'.
4. **Đối chứng:** thống nhất một dạng: mua-giữ với tỷ trọng cố định bằng tỷ trọng trung bình của luật ở cùng kỳ (như chuẩn tĩnh voltarget), và mua-giữ 100% chỉ để tham khảo.

**Cho Codex lượt 3 (cuối):** chốt bảng ngưỡng dev/holdout cuối cùng gọn trong ≤10 dòng; chỉ ra điều gì trong kế hoạch nên bỏ cho gọn.
## Codex · lượt 3/3

**Đăng ký cả bốn luật trước lần dev đầu.** Chạy ETH → PAXG bằng Binance, rồi SPY → E1VFVN30 khi có dữ liệu cổ phiếu. Mỗi luật chỉ mua hoặc giữ tiền mặt. Hiệu quả của cả bốn luật **chưa xác minh**.

- **ETHUSDT spot**, dev từ 01/01/2020. Cuối Chủ nhật UTC, giữ ETH nếu lợi suất 28 ngày của ETHBTC dương.
- **PAXGUSDT spot**, dev từ 01/01/2021. Mua khi D1 đóng trên đỉnh 55 ngày trước, bán khi đóng dưới đáy 20 ngày trước.
- **SPY**, dev từ 01/01/2010. Cuối tuần, giữ SPY nếu giá đóng điều chỉnh trên SMA100 phiên.
- **E1VFVN30**, dev từ 01/01/2016. Cuối tuần, mua nếu lợi suất điều chỉnh 5 phiên ≤ −3% và đang giữ tiền mặt. Bán ở mở cửa T+5 tính từ ngày mua.

**Cổng cuối cùng.** Dev kết thúc trước 28/11/2024. Holdout chung `[28/11/2024, 28/11/2026)`. Mỗi kỳ bắt đầu bằng tiền mặt. Đối chứng mua–giữ với tỷ trọng **ban đầu** bằng tỷ trọng NAV bình quân dev của luật, khóa trước holdout. Dùng mua–giữ 100% làm tham chiếu. Δ là lợi suất ngày ròng của luật trừ đối chứng.

| Cổng | Dev | Holdout |
|---|---|---|
| Vòng mua–bán đã khớp | ≥12 | ≥4 |
| NAV ròng | CAGR > 0, drawdown tối đa ≤ đối chứng | Cùng ngưỡng |
| Vượt đối chứng | Δ trung bình > 0 toàn kỳ và ở ≥3/4 đoạn bằng nhau | Δ trung bình > 0 và `p ≤ 0,0125` |
| Stress chi phí | Δ trung bình > 0 khi nhân đôi phí giao dịch và trượt giá | Cùng ngưỡng |

Dùng stationary bootstrap một phía trên Δ, khối trung bình 20 phiên. Bonferroni chia cho cả bốn luật, kể cả mã dừng sớm. Đếm vòng trước khi chấm P&L. Dưới sàn ghi **thiếu mẫu**, trượt cổng thì dừng. Chạy dev một lần mỗi mã. Qua dev và được duyệt mới mở holdout một lần. Qua holdout mới chạy giấy. [Bootstrap](https://doi.org/10.1080/01621459.1994.10476870) · [Bonferroni](https://doi.org/10.1080/01621459.1961.10482090)

**Dữ liệu và khớp lệnh.** Binance REST/Vision, Tiingo EOD và CafeF xuất theo năm. Lưu CSV gốc và SHA-256. Cổ phiếu dùng giá gốc để khớp và hạch toán chia tách, cổ tức vào NAV. Crypto khớp M1 lúc 00:01 UTC ngày sau tín hiệu. ETF khớp mở phiên kế. Việt Nam áp lô, trần/sàn và thanh toán theo lịch áp dụng, bỏ mua tại trần và hoãn bán tại sàn. [Binance](https://github.com/binance/binance-public-data) · [Tiingo](https://www.tiingo.com/documentation/end-of-day) · [CafeF](https://cafef.vn/du-lieu/lich-su-giao-dich-e1vfvn30-1.chn) · [HOSE](https://staticfile.hsx.vn/Uploads/UploadDocuments/2453338/HTGD_Quy%20dinh%20can%20biet%20khi%20GDCK%20tren%20HOSE_T2.2026.pdf)

Chi phí mỗi chiều giả định, **chưa xác minh**. ETH 0,10% phí + 0,02% trượt, PAXG 0,10% + 0,10%, SPY 0% + 0,02%, Việt Nam 0,15% + 0,10% và thêm 0,10% thuế chiều bán. Khóa vốn và hạn mức thanh khoản PAXG trước dev. Độ phủ CafeF và spread lịch sử PAXG **chưa xác minh**.

**Bỏ khỏi vòng đầu** XAU perp, bán khống, SL/TP nội phiên, tự động hóa CafeF và mở rộng sang rổ altcoin hoặc cổ phiếu riêng lẻ. Bỏ R và Calmar khỏi cổng. Thêm `1d` vào `data.py`, dùng một vòng NAV D1 dựa trên `voltarget.py` và một ca tổng hợp kiểm tra khớp phiên sau cùng khóa thanh toán.

## Gemini · lượt 2/3 và 3/3
Bỏ qua (hết quota, xem lượt 1).

## Claude · lượt 3/3
Chấp nhận bảng cổng của Codex lượt 3. Hai điều chỉnh khi viết kế hoạch chung: (1) mọi con số chi phí và tần suất tín hiệu ghi 'chưa xác minh' và phải được người dùng chốt theo tài khoản thật trước khi chạy dev; (2) giai đoạn B (SPY, VN) chỉ bắt đầu khi người dùng tự cung cấp quyền truy cập dữ liệu (API key Tiingo, file CafeF) — bot không tạo tài khoản. Kết thúc thảo luận.
