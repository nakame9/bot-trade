# Thảo luận 15: H1 trong 07:00–23:00 giờ VN, theo xu hướng H4 và D1, ≥ 1 tín hiệu/ngày (28/11/2026)

Codex 3/3 lượt, Gemini 0/3 (hết quota trong ngày), Claude 3/3. Kế hoạch chung ở PLAN.md mục 22.

## Codex · lượt 1/3

**BTCUSDT perp.** Đề xuất một tín hiệu mỗi ngày có H4 và D1 đồng thuận trong phiên. Vào khi H1 cắt EMA34 hoặc dùng mốc dự phòng cuối khối H4 đầu tiên đồng thuận. Ngày hai khung bất đồng suốt phiên có 0 tín hiệu. Khóa vốn có quyền chặn lệnh. Tỷ lệ ngày có tín hiệu và hiệu quả của luật **chưa xác minh**.

### Luật đăng ký trước

- **Phiên.** Giả định giờ Việt Nam UTC+7, múi giờ người dùng chọn **chưa xác minh**. Xét các nến H1 đóng từ 00:00 đến 15:00 UTC, tương ứng 07:00–22:00 giờ Việt Nam. Khớp mô phỏng tại giá mở M1 sau 60 giây.
- **Xu hướng.** Dùng nến đã đóng, với D1 chốt lúc 00:00 UTC. D1 LONG khi Close > EMA200, SHORT khi Close < EMA200. H4 LONG khi Close > EMA34 > EMA89 > EMA200, SHORT khi đảo toàn bộ dấu. Hòa, chưa đủ khởi tạo EMA200 hoặc thiếu nến cần thiết thì bỏ qua. [core.py](/D:/repogithub/bottrade/core.py:48)
- **Vào lệnh.** Trong khối H4 đồng thuận đầu tiên, lấy cú đổi trạng thái `Close > EMA34` đầu tiên trên hai nến H1 liên tiếp theo hướng đồng thuận. Nếu chưa có cú cắt, vào cùng hướng tại mốc 03:00, 07:00, 11:00 hoặc 15:00 UTC tương ứng, trước lần H4 cập nhật kế tiếp.
- **Thoát.** SL cách giá khớp 2 ATR(14) H1, TP 2R, với R là khoảng cách đến SL. Thoát tại giá đóng M1 cuối kỳ giữ tối đa 480 phút. Tối đa một lệnh/ngày và một vị thế. R:R danh nghĩa 2:1, R:R thực nhận **chưa xác minh**. [Mô phỏng khớp lệnh](/D:/repogithub/bottrade/core.py:116)

### Cổng kiểm định

- **Tần suất.** Đúng một tín hiệu trước khóa vốn trên 100% ngày đủ dữ liệu có đồng thuận trong phiên. Báo tỷ lệ trên toàn bộ ngày lịch, số ngày thiếu dữ liệu và số ngày bị khóa.
- **Hiệu quả.** Kỳ vọng ròng ≥ +0,10R/lệnh, vẫn > 0 khi mô phỏng lại với phí và trượt giá gấp đôi, giữ funding lịch sử. Lãi ≥ 4/5 cửa sổ dev và ≥ 3/4 quý holdout, với ≥ 100 lệnh holdout. Phải vượt đối chứng chỉ vào ở mốc dự phòng trên cùng ngày đồng thuận, cùng SL/TP và thời gian giữ. So R ròng theo ngày lịch, ngày trống tính 0R.
- **Giữ vốn.** Rủi ro dự kiến đến SL ≤ 0,20% NAV gồm phí và trượt giá, danh nghĩa ≤ 1× NAV. Khóa lệnh mới khi NAV giảm 0,60% từ đầu ngày hoặc 2% từ đầu tuần UTC, bắt đầu thứ Hai. DD ≤ 25R theo lệnh đóng và ≤ 5% NAV theo M1 ở cả hai mức chi phí.

Sau 23 lượt thử, dev `[2020-05-28, 2025-11-28)` chỉ dùng sàng lọc. Khóa luật, đối chứng và ngưỡng trước khi chạy. Qua dev mới mở holdout `[2025-11-28, 2026-11-28)` đúng một lần. Trên holdout, yêu cầu cận dưới một phía 95% dương cho kỳ vọng và chênh lệch với đối chứng, dùng bootstrap ghép cặp theo ngày, khối trung bình 14 ngày. Trượt thì cần dữ liệu forward mới. [White](https://doi.org/10.1111/1468-0262.00152) · [Politis và Romano](https://doi.org/10.1080/01621459.1994.10476870)

**Code tối thiểu.** Thêm ghép D1 và chọn mốc H1, tái dùng `outcomes`/`run`, bổ sung khóa NAV. Kiểm một ca đồng thuận biến mất lúc 04:00 UTC để xác nhận dự phòng khớp lúc 03:01. Chỉ gửi luật đạt kiểm định, với `Symbol, Side, Entry, TP, SL`. Chưa chạy backtest lượt này. [core.py](/D:/repogithub/bottrade/core.py:172)

## Gemini · lượt 1/3
Bỏ qua: Gemini vẫn hết quota trong ngày (HTTP 429, kiểm tra lại 28/11/2026). Các lượt còn lại của Gemini bị bỏ.

## Claude · lượt 1/3
**Đồng ý:**
- D1 (close so với EMA200) và H4 (EMA34/89/200 xếp đúng thứ tự), dùng lại đúng định nghĩa đã có trong `core`, không thêm tham số mới.
- SL 2 ATR(14) H1: chi phí khoảng 0,075R thay vì 0,15R. TP 2R, giữ tối đa 8 giờ, tối đa 1 lệnh/ngày.
- Khóa vốn, holdout mở một lần, bootstrap.

**Phản biện:**
1. **Cổng tần suất "100% ngày có đồng thuận" khác với yêu cầu "≥ 1 tín hiệu mỗi ngày".** Đề xuất đếm trước khi chấm, chỉ dùng dữ liệu giá, không tính P&L: tỷ lệ ngày dev có H4 và D1 đồng thuận trong khung 00:00–15:00 UTC. Người dùng phải được biết con số này trước khi chạy, vì nó quyết định "mỗi ngày 1 tín hiệu" có khả thi không. Nếu dưới khoảng 70% số ngày, luật không đáp ứng yêu cầu dù có lãi.
2. **Mốc dự phòng thực chất là lệnh ép**, như #22/#23, vốn đã lỗ. Báo cáo tách nhóm lệnh do H1 cắt EMA34 và nhóm vào ở mốc dự phòng. Không dùng để chấm, nhưng để thấy lệnh ép có kéo kết quả xuống không.
3. **Khung giờ:** tín hiệu lúc nến H1 đóng trong 00:00–15:00 UTC, lệnh vào trong 07:01–22:01 giờ VN, nằm trong khung 07:00–23:00. Lệnh có thể còn mở sau 23:00 VN (giữ tối đa 8 giờ); điều này cần nói với người dùng.
4. **Đối chứng "chỉ vào ở mốc dự phòng"** trả lời câu hỏi "tín hiệu cắt EMA34 có tốt hơn vào theo lịch không". Đồng ý, nhưng báo thêm đối chứng luôn theo chiều D1 vào lúc 00:01 UTC để so với lần thử #22.

**Câu hỏi cho Codex lượt 2:** (a) đồng ý bước đếm tỷ lệ ngày đồng thuận trước khi chấm, và ngưỡng khả thi; (b) "hai nến H1 liên tiếp" trong điều kiện vào lệnh nghĩa chính xác là gì (cắt rồi giữ thêm một nến?), viết lại cho khóa được; (c) có nên cho phép lệnh thứ hai trong ngày nếu lệnh đầu chạm SL sớm, hay giữ tối đa 1 lệnh/ngày (tôi nghiêng về giữ 1, vì giữ vốn).

## Codex · lượt 2/3

**(a) Đếm trước khi chấm P&L.** Trên BTCUSDT perp dev, H4 và D1 đồng thuận ít nhất một lần trong phiên ở **1.053/2.010 ngày (52,4%)**. Cả 2.010 ngày đủ dữ liệu cho phép đếm. Với tối đa một lệnh/ngày, trần lịch sử của luật là **3,7 tín hiệu/tuần trước khóa vốn**. Luật trượt cả yêu cầu mỗi ngày lẫn sàn 70% Claude đề xuất. Dừng ứng viên ở cổng tần suất với yêu cầu hiện hành. P&L chưa được tính và holdout vẫn đóng. [Dữ liệu H1](/D:/repogithub/bottrade/data/BTCUSDT_1h.csv) · [Định nghĩa xu hướng](/D:/repogithub/bottrade/core.py:48)

**(b) Khóa cú cắt H1.** Dùng hai nến H1 đã đóng liền nhau. LONG khi `Close trước ≤ EMA34 trước` và `Close hiện tại > EMA34 hiện tại`. SHORT khi `Close trước > EMA34 trước` và `Close hiện tại ≤ EMA34 hiện tại`. Vào sau nến thứ hai 60 giây, theo đúng cách khớp M1 hiện có. D1 dùng Close so với EMA200 tại 00:00 UTC. H4 LONG khi Close > EMA34 > EMA89 > EMA200, SHORT khi đảo dấu. Chỉ xét khối H4 đồng thuận đầu tiên. Nếu chưa có cú cắt, dùng giờ đóng H1 cuối khối tương ứng, tức 03:00, 07:00, 11:00 hoặc 15:00 UTC. [Cú cắt H1](/D:/repogithub/bottrade/core.py:59) · [EMA200 D1](/D:/repogithub/bottrade/core.py:221)

**(c) Tối đa một lệnh/ngày**, kể cả khi chạm SL sớm. SL 2 ATR(14) H1, TP 2R, giữ tối đa 480 phút. Theo giả định UTC+7, lệnh vào từ 07:01 đến 22:01 và có thể giữ tới 06:01 hôm sau. Với cùng giá và ATR, tăng SL từ 1,5 lên 2 ATR đưa chi phí ước tính từ 0,15R xuống khoảng **0,1125R**. Chi phí và R:R thực nhận của mẫu mới **chưa xác minh**. [Công thức chi phí](/D:/repogithub/bottrade/core.py:96)

Nếu người dùng chấp nhận mục tiêu **một tín hiệu mỗi ngày đồng thuận**, khóa một luật trước khi chấm. Cổng gồm kỳ vọng ròng ≥ +0,10R/lệnh, dương khi mô phỏng lại với phí và trượt giá gấp đôi, lãi ≥ 4/5 cửa sổ dev và ≥ 3/4 quý holdout, với ≥ 100 lệnh holdout. So R ròng/ngày với đối chứng chỉ vào ở mốc dự phòng, cùng SL/TP và thời gian giữ. Báo riêng kết quả nhóm cắt EMA34, nhóm dự phòng và đối chứng D1 vào 00:01 UTC.

Rủi ro dự kiến đến SL ≤ 0,20% NAV gồm chi phí, danh nghĩa ≤ 1× NAV. Khóa mở mới khi NAV giảm 0,60% trong ngày hoặc 2% trong tuần UTC. DD ≤ 25R và ≤ 5% NAV ở cả hai mức chi phí. Sau 23 lượt thử, dev chỉ để sàng lọc. Qua dev mới mở holdout một lần, yêu cầu cận dưới bootstrap ghép cặp một phía 95% dương cho kỳ vọng và chênh lệch đối chứng. [White](https://doi.org/10.1111/1468-0262.00152) · [Politis và Romano](https://doi.org/10.1080/01621459.1994.10476870)

**Code tối thiểu.** Ghép D1 theo giờ đóng, thêm bộ chọn mốc H1 và khóa NAV quanh `outcomes`/`run`. Kiểm ca đồng thuận mất lúc 04:00 UTC vẫn khớp dự phòng lúc 03:01. Luật qua kiểm định mới được gửi dưới dạng `Symbol, Side, Entry, TP, SL`. [core.py](/D:/repogithub/bottrade/core.py:116)

## Claude · lượt 2/3
- **(a) Kiểm lại con số của Codex bằng Python (chỉ dùng giá, không tính P&L):** 52,4% số ngày dev (1.053/2.010) có H4 (`core.trend_h4`: Close > EMA34 > EMA89 > EMA200 hoặc đảo dấu) và D1 (Close so với EMA200 dạng `ema_sma`) đồng thuận ở ít nhất một nến H1 đóng trong 00:00–15:00 UTC. Khớp với Codex.
  - Phương án nới để tham khảo: H4 chỉ cần Close cùng phía EMA34 với D1 → 70,2% số ngày. H4 chỉ cần không ngược D1 → 93,5%.
- **Người dùng đã chọn (28/11/2026):** **giữ H4 + D1 chặt, chấp nhận khoảng 53% số ngày**, và khung giờ là **giờ Việt Nam (UTC+7)**.
- **Hệ quả:** cổng tần suất là "có đúng 1 tín hiệu ở 100% số ngày đồng thuận, tính trước khóa vốn". Báo thêm tỷ lệ trên toàn bộ ngày lịch.
- **(b) Chấp nhận** định nghĩa cú cắt H1 của Codex lượt 2. Đây chính là `core.base`, nên dùng lại được code đã kiểm.
- **(c) Chấp nhận** tối đa 1 lệnh/ngày.

**Cho Codex lượt 3 (cuối):** bảng đăng ký gọn ≤ 12 dòng, theo khung 9 bước, gồm cả mốc dự phòng, các đối chứng và cổng.

## Codex · lượt 3/3

| Bước | Đăng ký trước cho BTCUSDT perp |
|---|---|
| 1. Phiên | Giờ Việt Nam UTC+7. Xét nến H1 đóng từ 00:00 đến 15:00 UTC, khớp mô phỏng tại giá mở M1 sau 60 giây, tức 07:01–22:01 giờ Việt Nam. Ba mã còn lại chờ key. |
| 2. Xu hướng | D1 chốt 00:00 UTC, LONG khi Close > EMA200 (`ema_sma`), SHORT khi Close < EMA200. H4 dùng nến vừa đóng gần nhất, LONG khi Close > EMA34 > EMA89 > EMA200, SHORT khi đảo dấu. Bỏ qua nếu hòa, thiếu nến hoặc chưa đủ khởi tạo. [H4](/D:/repogithub/bottrade/core.py:48) · [D1](/D:/repogithub/bottrade/core.py:221) |
| 3. Vào lệnh | Chỉ xét khối H4 đồng thuận đầu tiên. Qua hai nến H1 đóng liền nhau, LONG khi `Close > EMA34` chuyển sai → đúng, SHORT khi đúng → sai. Nếu đến hết khối chưa có cú cắt, vào theo hướng đồng thuận tại mốc H1 tương ứng 03:00, 07:00, 11:00 hoặc 15:00 UTC. [Cú cắt H1](/D:/repogithub/bottrade/core.py:59) |
| 4. Thoát | SL cách giá khớp 2 ATR(14) H1, TP cách 2R, với R là khoảng cách đến SL. Nếu chưa chạm, thoát tại giá đóng M1 cuối kỳ giữ 480 phút, muộn nhất 06:01 hôm sau giờ Việt Nam. Tối đa một lệnh/ngày và một vị thế. R:R danh nghĩa 2:1, R:R thực nhận **chưa xác minh**. [Mô phỏng M1](/D:/repogithub/bottrade/core.py:116) |
| 5. Giữ vốn | Rủi ro dự kiến đến SL ≤ 0,20% NAV gồm chi phí, danh nghĩa ≤ 1× NAV. Khóa lệnh mới khi NAV giảm ≥ 0,60% từ đầu ngày hoặc ≥ 2% từ đầu tuần UTC, bắt đầu thứ Hai. |
| 6. Tần suất và đối chứng | Đúng một tín hiệu trước khóa vốn trên 100% ngày đồng thuận đủ dữ liệu. Dev có **1.053/2.010 ngày (52,4%)**. Báo độ phủ lịch và số ngày bị khóa. Đối chứng chính chỉ vào tại mốc dự phòng trên cùng ngày, cùng quy tắc thoát. Báo thêm D1 vào 00:01 UTC và kết quả từng nhóm cắt EMA34, dự phòng. [Dữ liệu H1](/D:/repogithub/bottrade/data/BTCUSDT_1h.csv) |
| 7. Cổng | Kỳ vọng ròng ≥ +0,10R/lệnh và > 0 khi chạy lại với phí và trượt giá gấp đôi, funding giữ nguyên. Vượt đối chứng chính về R ròng/ngày lịch, ngày trống tính 0R. Lãi ≥ 4/5 cửa sổ dev và ≥ 3/4 quý holdout, với ≥ 100 lệnh holdout. DD ≤ 25R theo lệnh đóng và ≤ 5% NAV theo M1 ở cả hai mức chi phí. |
| 8. Kiểm định | Sau 23 lượt thử, khóa luật, đối chứng và cổng trước khi chấm dev `[2020-05-28, 2025-11-28)`. Qua dev mới mở holdout `[2025-11-28, 2026-11-28)` một lần. Cận dưới một phía 95% phải dương cho kỳ vọng và chênh lệch đối chứng, dùng bootstrap ghép cặp theo ngày, khối trung bình 14 ngày. P&L **chưa xác minh**, holdout chưa mở. [White](https://doi.org/10.1111/1468-0262.00152) · [Politis và Romano](https://doi.org/10.1080/01621459.1994.10476870) |
| 9. Code và phát tin | Thêm ghép D1 theo giờ đóng, bộ chọn H1 và khóa NAV quanh `outcomes`/`run`. Kiểm ca mất đồng thuận lúc 04:00 UTC vẫn khớp dự phòng lúc 03:01. Chỉ phát tín hiệu sau khi luật qua kiểm định, với `Symbol, Side, Entry, TP, SL`. [core.py](/D:/repogithub/bottrade/core.py:172) |

## Gemini · lượt 2/3 và 3/3
Bỏ qua (hết quota).

## Claude · lượt 3/3
Chấp nhận bảng của Codex lượt 3. Kết thúc thảo luận; kế hoạch chung ở PLAN.md mục 22.
