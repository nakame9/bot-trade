# Kế hoạch: BTC signal bot (tối ưu trước, lõi tăng độ chính xác)

Lập ngày 28/11/2026. Kế hoạch này là kết quả thảo luận giữa Codex (3/3 lượt) và Claude (3/3 lượt). Gemini bị bỏ qua vì hết quota (lỗi 429).
Toàn văn thảo luận nằm ở `discussion_log.md`.

## 1. Mục tiêu và nguyên tắc
- **Thước đo chính:** "độ chính xác" là **kỳ vọng lợi nhuận ròng ngoài mẫu tính theo R**. R là mức rủi ro ban đầu, tức khoảng cách tới SL. Win rate chỉ dùng để mô tả.
- **Ai quyết định:** tín hiệu do quy tắc trong code đưa ra, và lớp rủi ro có quyền phủ quyết. LLM chỉ được viết đoạn nhận định, chặn tín hiệu hoặc giảm khối lượng. LLM được làm sau cùng và là tùy chọn.
- **Phạm vi hiện tại:** chỉ gửi tín hiệu qua Telegram, chưa tự đặt lệnh thật.
- **Thay đổi chiến lược:** mọi thay đổi phải qua backtest và được người dùng duyệt.

## 2. Cấu trúc (một chương trình Python, ba phần)
- `data.py`: tải và lưu cache nến BTCUSDT perpetual (M1, H1, H4) cùng lịch sử funding từ dữ liệu công khai của Binance, lưu bằng CSV. Có bước kiểm tra chất lượng dữ liệu.
- `core.py`: chỉ báo, quy tắc tín hiệu, lớp rủi ro, backtest và các chỉ số đánh giá. Backtest và bot dùng **chung** phần này.
- `bot.py`: chạy sau mỗi lần đóng nến H1 (Task Scheduler) và gửi Telegram. Token đọc từ biến môi trường.

## 3. Quy tắc nền và 6 cấu hình đăng ký trước
**Quy tắc chung cho cả 6 cấu hình:**
- Vào lệnh bằng giá market tại giá mở M1 đầu tiên sau độ trễ giả định 60 giây.
- SL đặt cách 1,5 × ATR(14) của H1. TP ở mức 2R. Đóng lệnh sau tối đa 24 giờ.
- Mỗi lần chỉ giữ một vị thế.

| | Cấu hình |
|---|---|
| A | Khung H4: EMA34, EMA89, EMA200 xếp đúng thứ tự theo hướng lệnh. Khung H1: giá đóng cửa cắt qua EMA34 theo cùng hướng đó |
| B | A + ADX(14) trên H4 ≥ 20 |
| C | A + khối lượng nến kích hoạt ≥ 1,2 lần trung vị của 20 nến H1 trước đó |
| D | A + chặn lệnh khi funding đã công bố nằm trong 10% bất lợi nhất cho hướng lệnh, xét trong 90 ngày trước |
| E | A + ADX + khối lượng |
| F | Giữ điều kiện H4 của A, thêm trường hợp nến H1 chạm EMA34 rồi đóng thuận xu hướng. **Chỉ chạy F nếu bước đếm mẫu cho thấy A quá ít lệnh** |

Không thêm cấu hình nào khác sau khi đã xem kết quả, trừ khi ghi lại nó là một cấu hình mới.

**Lớp rủi ro (mô phỏng):**
- Mỗi lệnh rủi ro 0,25% vốn.
- Ngừng mở lệnh mới khi vốn giảm 1% so với đầu ngày. Ngày được tính lại từ 00:00 UTC.

## 4. Các giai đoạn và điều kiện qua
**Giai đoạn 0: Dữ liệu và đếm mẫu**
- Chuẩn hóa toàn bộ dữ liệu về múi giờ UTC.
- Kiểm tra nến trùng, nến thiếu, OHLCV sai và đủ lịch sử để khởi tạo chỉ báo. Nến thiếu thì tải lại. Nếu vẫn thiếu thì chặn tín hiệu ở đoạn đó và đánh dấu lệnh nào đi qua khoảng trống.
- Viết unit test cho việc ghép H1 với H4: tại mỗi thời điểm chỉ được dùng nến H4 **đã đóng**. Kiểm tra cả ngay tại ranh giới nến H4 và trường hợp nến đến trễ.
- Đếm số tín hiệu mỗi tháng trên tập phát triển. Nếu dự phóng 6 tháng ra dưới 100 lệnh thì chọn holdout 12 tháng. **Quyết định này chốt trước khi xem kết quả.**

**Giai đoạn 1: Backtest và chọn cấu hình**
- **Dữ liệu:** nhắm tới khoảng 36 tháng. Khóa riêng 6 tháng cuối (hoặc 12 tháng) làm holdout, tức tập kiểm định cuối chưa ai được xem.
- **Walk-forward:** hiệu chỉnh trên 12 tháng, kiểm tra trên 3 tháng kế tiếp, mỗi vòng trượt tới 3 tháng.
- **Mô phỏng chi phí trên nến M1:**
  - Phí taker hai chiều, spread và trượt giá.
  - Funding lịch sử theo đúng thời điểm `fundingTime`. Funding dương thì phe long trả phe short.
  - Nếu SL và TP cùng bị chạm trong một nến thì tính là SL.
- **Chi phí quy ra R cho từng lệnh,** dựa trên khoảng SL thật của lệnh đó. Báo cáo kỳ vọng theo từng nhóm ATR.
- **So với vào lệnh ngẫu nhiên:**
  - 1000 lượt vào lệnh ngẫu nhiên, cùng tháng, cùng hướng, cùng nhóm biến động, cùng luật thoát và chi phí.
  - Chiến lược phải tốt hơn phân vị 95 của nhóm ngẫu nhiên. Đây là chỉ số chẩn đoán.
- **Độ bất định:** bootstrap theo khối tuần để ước lượng sai số và độ dài chuỗi thua.
- **Kết quả giai đoạn:** chọn **một** cấu hình.

**Giai đoạn 2: Holdout (chỉ dùng một lần)**
Cấu hình được chọn phải đạt đủ các điều kiện:
- ≥ 100 lệnh.
- Kỳ vọng ròng ≥ 0,10R/lệnh.
- Profit factor ≥ 1,2.
- Drawdown tối đa ≤ 12R.
- Ít nhất 2/3 số cửa sổ walk-forward có lãi ròng.
- Kỳ vọng vẫn dương khi nhân đôi phí, spread và trượt giá.

Nếu một bộ lọc được thêm vào, nó phải tăng kỳ vọng thêm ≥ 0,05R/lệnh và không làm giảm tổng R ròng mỗi tháng.
Sau khi chốt cấu hình, chạy lại y nguyên trên ETH và SOL, không chỉnh thêm gì, chỉ để xem kết quả có chuyển sang tài sản khác được không. Quyết định qua hay không vẫn dựa trên BTC.

**Nếu không qua holdout:** dừng lại, hoặc sửa trên tập phát triển rồi kiểm định bằng **dữ liệu forward mới**. Không được sửa rồi chạy lại trên chính holdout cũ.

Tham chiếu (với TP +2R, SL −1R, chi phí 0,15R):
- Hòa vốn cần win rate 38,3%.
- Kỳ vọng +0,10R cần win rate 41,7%.
- Profit factor 1,2 cần win rate 42,7%.

Lệnh bị đóng do hết 24 giờ sẽ làm kết quả thực tế lệch khỏi các con số này.

**Giai đoạn 3: Chạy giấy qua Telegram (≥ 30 ngày và ≥ 30 tín hiệu)**
- **Mục đích:** nghiệm thu vận hành, không phải chứng minh chiến lược có lời.
- **Đo:**
  - Độ trễ gửi tin.
  - Chênh lệch theo R giữa giá lúc thật sự gửi và entry trong mô phỏng.
  - Tín hiệu và quyền phủ quyết có khớp khi chạy lại hay không.
- **Ngưỡng vận hành:** chốt trước khi bắt đầu chạy giấy.
- **Mỗi tin nhắn ghi:** phiên bản cấu hình, kỳ kiểm định, số lệnh ngoài mẫu, win rate, R trung bình, kỳ vọng R ròng, chuỗi thua dài nhất. **Chỉ dùng số liệu ngoài mẫu.**

**Giai đoạn 4: Lõi tăng độ chính xác (sau bản đầu tiên)**
1. Bộ lọc thị trường (ADX) và funding: đã nằm trong cấu hình B, D, E.
2. Meta-labeling: mô hình máy học dự đoán tín hiệu sẽ chạm TP hay SL trước.
   - Chỉ bắt đầu khi đã có ≥ 300 tín hiệu ngoài mẫu.
   - Tách dữ liệu theo thời gian, hiệu chỉnh xác suất.
   - Mô hình chỉ được chặn tín hiệu, đánh giá theo cùng các ngưỡng ở giai đoạn 2.
3. Open interest và tỷ lệ long/short: chỉ thêm khi xác minh được nguồn dữ liệu lịch sử dài.
4. Dùng LLM viết đoạn "Nhận định": làm sau cùng, chỉ để dễ đọc.

## 5. Kết quả thảo luận
- **Đề xuất gốc của Codex:** quy tắc nền, walk-forward, holdout, ngưỡng đạt, mức rủi ro mỗi lệnh.
- **Claude bổ sung và Codex đồng ý:**
  - Đếm mẫu trước khi chốt ngưỡng.
  - Unit test chống nhìn trước dữ liệu khi ghép H1 với H4.
  - So với vào lệnh ngẫu nhiên.
  - Chạy thử trên ETH và SOL.
  - Chi phí tính theo R cho từng lệnh.
  - Holdout chỉ dùng một lần.
  - Chạy giấy đánh giá theo vận hành, không theo lời lỗ.
- **Claude sửa đề xuất của Codex:**
  - Chi phí cố định 0,15R đổi thành tính theo từng lệnh.
  - Cấu hình F chỉ chạy khi có điều kiện đã khai báo trước.
- **Codex sửa đề xuất của Claude:**
  - Nhóm vào lệnh ngẫu nhiên phải ghép theo tháng, hướng và biến động.
  - Kết quả ETH và SOL chỉ để tham khảo, BTC quyết định.
  - Giữ một chương trình, lưu bằng CSV.
- **Hoãn lại:** meta-labeling, open interest, tỷ lệ long/short, entry dạng vùng giá (lệnh limit), LLM, giao dịch thật.

## 6. Vòng bổ sung "lý do" (bộ lọc)

Ngày 28/11/2026, thảo luận lần 2 giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì `-m auto` cũng trả về lỗi 429.
Toàn văn thảo luận nằm ở `discussion_log_2_factors.md`.

**Chỉ dựa vào EMA thì có hiệu quả không:** hiện chưa biết. Quy tắc EMA được dùng làm mốc đối chứng. Mỗi lý do mới phải chứng minh nó làm kết quả tốt hơn mốc đó. Thêm lý do không tự động làm bot chính xác hơn: mỗi bộ lọc làm giảm số lệnh và làm tăng nguy cơ tối ưu nhầm vào nhiễu. **Phần lớn bộ lọc dự kiến sẽ bị loại, và đó là phương pháp đang làm đúng việc của nó.**

**Điều kiện để bắt đầu vòng này:** cấu hình thắng trong A–F phải qua được holdout. Nếu cấu hình nền trượt thì không làm vòng này, vì bộ lọc không cứu được một quy tắc không có lợi thế.

Ký hiệu: P là giá đóng cửa của nến H1 vừa đóng. R₀ = 1,5 × ATR(14) H1, chính là khoảng cách SL.

| Thứ tự làm | Bộ lọc, chặn tín hiệu khi | Dữ liệu cần |
|---|---|---|
| 1. Chi phí | Chi phí khứ hồi ước tính tại giá P lớn hơn 0,25R₀ | OHLC H1 cùng giả định phí và trượt giá, chốt trước |
| 2. Khoảng trống tới mục tiêu | LONG: 0 < đỉnh ngày UTC trước − P < R₀. SHORT: 0 < P − đáy ngày UTC trước < R₀. Nếu giá đã ở tại mốc hoặc phá qua mốc thì **không chặn** | High/low ngày, gộp từ nến H1 |
| 3. Đuổi giá | Khoảng cách từ P tới EMA34 H1 lớn hơn 1 ATR(14) H1 | OHLC H1 |
| 4. Dòng lệnh taker | Tỷ trọng khối lượng taker thuận hướng ≤ 50% trên nến kích hoạt. Chỉ thử nếu ở bước 0 bộ lọc này chặn trong khoảng 10–60% số tín hiệu | Cột taker-buy volume trong nến Binance |

**Cách kiểm định:**
- **Từng bộ lọc riêng lẻ:** mỗi bộ lọc được thử **riêng** so với cùng một cấu hình nền đã khóa, không cộng dồn. Cột thứ tự ở bảng trên chỉ là thứ tự viết code.
- **Đo tỷ lệ chặn trước:** ở bước 0, đo xem bộ lọc chi phí và bộ lọc taker chặn bao nhiêu phần trăm tín hiệu. Việc này làm trước khi xem lời lỗ.
- **Phép thử thống kê:** so sánh từng tuần bằng bootstrap ghép cặp, rồi hiệu chỉnh Holm cho toàn bộ các phép thử. Holm giúp tránh việc thử nhiều bộ lọc rồi có một cái trông tốt chỉ do may mắn.
- **Điều kiện qua:** bộ lọc phải đạt các ngưỡng gốc, tăng kỳ vọng thêm ít nhất 0,05R/lệnh, và lời ròng theo R của từng tháng không giảm.
- **Xác nhận:** holdout ban đầu đã dùng hết khi kiểm định cấu hình nền. Vì vậy bộ lọc được xác nhận bằng **dữ liệu forward mới**, tức dữ liệu sinh ra sau thời điểm khóa.
  - Trước kỳ forward phải khóa: ứng viên, cấu hình nền, ngày bắt đầu và kết thúc, tiêu chí đạt.
  - Kết quả chỉ được mở khi hết kỳ.
  - Dưới 100 lệnh thì ghi là "chưa đủ mẫu".
  - Việc xác nhận có thể mất nhiều tháng.

**Hai mục mới trong tin nhắn Telegram:**
- **Lý do:** mỗi điều kiện đã áp dụng, kèm giá trị thực tế và ngưỡng. Ví dụ: "Taker mua 56% (ngưỡng >50%)".
- **Điểm cần lưu ý:** đóng vai trò "phản biện" bằng code, chỉ để hiển thị và ghi log, không dùng để quyết định:
  - Hôm đó là cuối tuần UTC.
  - Còn ≤ 1 giờ tới kỳ funding.
  - Còn ≤ 12 giờ tới FOMC hoặc CPI (chỉ bật khi đã xác minh được lịch công bố).
  - Khoảng cách từ giá tới EMA, tính theo ATR.

**Hoãn sang các vòng sau, mỗi vòng đăng ký riêng:**
- Tổ hợp tối đa 2 bộ lọc.
- Thay đổi cách thoát lệnh: dời SL về hòa vốn, trailing theo EMA34, chốt một phần ở 1R.
- Thay đổi khối lượng lệnh và hệ thống chấm điểm.
- Các dữ liệu khác: ΔOI (cần kiểm tra kho `metrics` của Binance), basis, ETH/BTC, DXY/Nasdaq, Fear & Greed, on-chain.
- Tin tức qua LLM, chỉ được dùng để chặn tín hiệu.

**Loại bỏ:** RSI và MACD, vì chúng cũng tính từ chuỗi giá giống EMA, gần như trùng thông tin.

**Kết quả thảo luận:**
- **Đề xuất gốc của Codex:** bốn bộ lọc, Holm, bootstrap ghép cặp.
- **Claude sửa đề xuất của Codex:**
  - Bộ lọc biến động thấp (ATR dưới P20) bị thay bằng bộ lọc khoảng trống, vì nó chặn trùng phần lớn tín hiệu với bộ lọc chi phí.
  - Bộ lọc taker phải đo tỷ lệ chặn trước khi được thử.
  - Thêm mục "Điểm cần lưu ý".
  - Tách việc thử cách thoát lệnh sang vòng riêng.
  - Xác nhận bộ lọc bằng dữ liệu forward.
- **Codex bổ sung:** ngưỡng 10–60% cho bộ lọc taker, và quy trình khóa kỳ forward trước khi chạy.

## 7. Kết quả giai đoạn 0 (28/11/2026, chi tiết ở `reports/phase0.md`)
- **Dữ liệu:** BTCUSDT perpetual H1 từ 01/07/2023 đến 28/11/2026, tổng 29.909/29.909 nến. Không có nến trùng, không thiếu nến, không có OHLCV sai.
- **Test chống nhìn trước dữ liệu** (`test_core.py`): đạt. Kiểm tra bằng cách cố ý cài lỗi rò dữ liệu thì test báo hỏng, chứng tỏ test hoạt động.
- **Số lệnh trên tập phát triển dài 30 tháng (khi để holdout 6 tháng):**
  - Cấu hình A: 571 tín hiệu thô, còn 257 lệnh sau khi giãn cách 24 giờ, tức khoảng 8,6 lệnh/tháng. Dự phóng 6 tháng được 51 lệnh, dưới mức 100.
  - Cấu hình F: 343 lệnh, khoảng 11,4 lệnh/tháng.
- **Quyết định theo quy tắc đã đăng ký trước:**
  - Holdout dài **12 tháng (28/11/2025 → 28/11/2026)**.
  - Tập phát triển từ **28/11/2023 → 28/11/2025**.
  - Cấu hình F được đưa vào thử, vì điều kiện "A thiếu mẫu" đã xảy ra.
  - Với holdout 12 tháng, A dự phóng khoảng 103 lệnh, sát ngưỡng 100. Nếu thêm bộ lọc thì số lệnh của A sẽ xuống dưới 100.
- **Tỷ lệ tín hiệu bị chặn**, đo trên tín hiệu A của tập 30 tháng, chưa xem lời lỗ:
  - Bộ lọc chi phí (> 0,25R) chặn 9,8%. Chi phí trung vị là 0,149R.
  - Bộ lọc taker (≤ 50%) chặn 13,0%, nằm trong khoảng 10–60%, nên **được giữ** để thử.

## 8. Kết quả giai đoạn 1 (28/11/2026, chi tiết ở `reports/phase1.md`)
- **Dữ liệu:**
  - M1 từ 27/11/2023 đến 27/11/2025: 1.054.080/1.054.080 nến, không thiếu, không lỗi.
  - Funding: 2.550 bản ghi.
  - Holdout bị cắt khỏi dữ liệu trước khi chạy, chưa bị xem.
- **Kết quả walk-forward** trên 4 cửa sổ, mỗi cửa sổ 3 tháng (tháng thứ 13–24 của tập phát triển). Chi phí cơ sở là 0,05% phí cộng 0,02% trượt giá mỗi chiều:
  - A: kỳ vọng −0,057R, 135 lệnh.
  - B: kỳ vọng −0,062R.
  - C: kỳ vọng +0,075R, 82 lệnh, lãi ở 3/4 cửa sổ, nhưng chuyển sang −0,083R khi nhân đôi chi phí.
  - D: kỳ vọng −0,036R.
  - E: kỳ vọng +0,080R, 60 lệnh, lãi ở 2/4 cửa sổ, chuyển sang −0,066R khi nhân đôi chi phí.
  - F: kỳ vọng −0,071R.
  - Quy trình tự chọn cấu hình tốt nhất ở mỗi cửa sổ cho kỳ vọng −0,068R.
- **Kết luận theo quy tắc đã chốt trước: không có cấu hình nào đủ điều kiện, nên không có ứng viên để chạy holdout.** Theo kế hoạch: dừng, hoặc thiết kế lại trên tập phát triển rồi kiểm định bằng dữ liệu forward mới.
- **Chẩn đoán (chỉ để tham khảo, không dùng để chọn):**
  - C là cấu hình duy nhất vượt phân vị 95 của vào lệnh ngẫu nhiên (thắng 97,7% số lượt). Nhưng khoảng tin cậy 90% của kỳ vọng là [−0,19; +0,33]R, tức vẫn chứa 0.
  - Ở hầu hết cấu hình, nhóm lệnh có chi phí thấp (SL rộng) cho kết quả tốt hơn.
  - Điều này ủng hộ việc thử bộ lọc chi phí, nhưng chỉ được làm trong một vòng mới có đăng ký trước.

## 9. Vòng nghiên cứu 2 (đăng ký trước ngày 28/11/2026, trước khi chạy)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi 503 lặp lại, kể cả sau một lần thử lại. Toàn văn ở `discussion_log_3_round2.md`.

**Holdout vẫn còn hợp lệ cho đúng một lần kiểm định.** Ở giai đoạn 0, phần dữ liệu thuộc holdout mới chỉ được kiểm tra chất lượng. Chưa có tín hiệu hay lời lỗ nào được tính trên đó.

**Hai biến thể** (biến thể I dựa trên C đã bị bỏ vì C chỉ có 82 lệnh, không thể đạt mức tối thiểu 100 lệnh):

| | Quy tắc |
|---|---|
| G | Cấu hình A, SL = 1,5 × ATR(14) H1. Chặn khi 0,0014 × P / khoảng SL > 0,25 (bộ lọc chi phí) |
| H | Cấu hình A, SL = 2,5 × ATR(14) H1 |

Cả hai giữ nguyên các thông số khác: TP 2R, đóng lệnh sau tối đa 24 giờ, vào lệnh ở nến M1 sau độ trễ 60 giây, lớp rủi ro gốc. Báo cáo kèm tỷ lệ lệnh đóng do hết 24 giờ và kỳ vọng của nhóm lệnh đó.

**Bước 1, chạy trên tập phát triển** (4 cửa sổ cũ). Một biến thể đạt khi thỏa tất cả:
- ≥ 100 lệnh.
- Lãi ở ≥ 3/4 cửa sổ.
- Kỳ vọng ròng ≥ 0,10R/lệnh.
- Kỳ vọng vẫn dương khi nhân đôi phí và trượt giá.

Nếu cả hai đạt, chọn biến thể có kỳ vọng cao hơn. Nếu bằng nhau thì chọn G.

**Bước 2, khóa:** chỉ làm sau khi người dùng duyệt. Khóa ứng viên, cấu hình A làm đối chứng, mô hình chi phí, quy tắc biên kỳ, và kỳ holdout UTC [28/11/2025, 28/11/2026). Holdout bắt đầu với vị thế trống.

**Bước 3:** chỉ sau khi khóa mới tải M1 và funding của holdout, rồi kiểm tra độ phủ dữ liệu.

**Bước 4, chạy holdout đúng một lần.** Ứng viên đạt khi thỏa tất cả:
- Các ngưỡng của bước 1, tính theo 4 quý.
- Profit factor ≥ 1,2.
- Drawdown ≤ 12R.
- Kỳ vọng hơn A ít nhất 0,05R/lệnh.
- R ròng bình quân mỗi tháng (tổng R chia 12) không thấp hơn A. Đây là sửa đổi cho vòng 2: §6 yêu cầu từng tháng, vòng 2 dùng bình quân tháng.

Dưới 100 lệnh thì ghi là thiếu mẫu.

**Kịch bản khả năng cao nhất là cả hai biến thể trượt ở bước 1.** Khi đó ghi nhận kết quả âm, dừng nhánh H1 và giữ holdout đóng. Nếu muốn thử hướng H4/D1 thì đó là một quyết định riêng, cần đăng ký mới và dữ liệu dài hơn (độ phủ dữ liệu từ 2019 chưa xác minh).

**Kết quả bước 1** (28/11/2026, chi tiết ở `reports/round2_dev.md`):
- A (đối chứng): −0,057R.
- G: −0,100R, 121 lệnh, lãi 2/4 cửa sổ.
- H: −0,079R, 111 lệnh, lãi 1/4 cửa sổ, 49% số lệnh đóng do hết 24 giờ.
- **Cả hai trượt cùng ba tiêu chí:** số cửa sổ có lãi, kỳ vọng tối thiểu 0,10R, và kỳ vọng khi nhân đôi chi phí.
- **Không có ứng viên.** Ghi nhận kết quả âm, dừng nhánh H1, holdout vẫn đóng.
- **Chẩn đoán, không dùng để quyết định:** nhóm lệnh đóng do hết 24 giờ có kỳ vọng dương (A: +0,32R). Phần lỗ đến từ các lệnh chạm SL. Nếu muốn nghiên cứu điều này thì phải mở một vòng đăng ký mới.

## 10. Nhánh H4/D1 (đăng ký trước ngày 28/11/2026, chờ người dùng duyệt rồi mới chạy)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi mạng "fetch failed". Toàn văn ở `discussion_log_4_h4d1.md`.

**Dữ liệu (đã kiểm chứng qua REST của Binance):** nến BTCUSDT perpetual có từ 08/09/2019, funding có từ 10/09/2019. Holdout [28/11/2025, 28/11/2026) vẫn chưa dùng.

**Quy tắc:**
- LONG khi nến D1 đã đóng gần nhất có giá đóng > EMA200, và giá đóng H4 cắt lên EMA34. SHORT ngược lại.
- Vào lệnh tại giá mở M1 sau 60 giây, mỗi lúc một vị thế, TP 2R.
- Nếu SL và TP cùng bị chạm trong một phút thì tính là SL.
- Phí 0,05% và trượt giá 0,02% mỗi chiều.
- Funding tính theo `markPrice` của bản ghi funding. Nếu thiếu thì dùng giá đóng M1 và đánh dấu bản ghi đó.

| Biến thể | SL theo ATR(14) H4 | Hạn giữ tối đa |
|---|---|---|
| J | 2× | 7 ngày |
| K | 3× | 7 ngày |
| L | 2× | 14 ngày |

**Tập phát triển [28/05/2020, 28/11/2025):** gồm một cửa sổ 18 tháng và bốn cửa sổ mỗi cửa sổ 1 năm. Một biến thể đạt khi thỏa tất cả:
- Trung vị số lệnh/năm ≥ 50. Đây là điều kiện khả thi, luôn được báo cáo trước tiên.
- Tổng ≥ 200 lệnh.
- Lãi ở ≥ 3/5 cửa sổ.
- Drawdown ≤ 25R, kèm báo cáo drawdown theo % vốn.

Nếu nhiều biến thể đạt, chọn biến thể có kỳ vọng cao nhất; bằng nhau thì ưu tiên theo thứ tự J → K → L.

**Holdout, chạy đúng một lần sau một lần duyệt riêng.** Ứng viên đạt khi:
- ≥ 50 lệnh.
- Drawdown ≤ 12R.

**Ngưỡng áp dụng cho cả tập phát triển và holdout:**
- Kỳ vọng ròng ≥ 0,10R/lệnh.
- Profit factor ≥ 1,2.
- Kỳ vọng vẫn dương khi nhân đôi chi phí.

**Gắn nhãn kết quả holdout.** Nếu đạt các ngưỡng trên thì tính cận dưới một phía 95% của kỳ vọng bằng stationary bootstrap theo ngày (10.000 lượt, khối trung bình 28 ngày):
- Cận dưới > 0: **"có bằng chứng dương"**.
- Cận dưới ≤ 0: **"chưa xác nhận"**.

Cả hai nhãn đều có thể sang chạy giấy nếu người dùng duyệt. Nếu thiếu mẫu hoặc trượt ngưỡng thì dừng nhánh.

**Giới hạn thống kê cần biết trước:**
- Với 50–100 lệnh, kiểm định chỉ có khoảng **12–16% khả năng** nhận ra một lợi thế thật cỡ +0,10R/lệnh.
- Muốn có 80% khả năng thì cần khoảng 1.400 lệnh.
- Vì vậy holdout gần như chắc chắn sẽ không đủ để "chứng minh". Việc xác nhận thật sự phải đến từ dữ liệu forward.

**Thứ tự thực hiện:**
1. Người dùng duyệt.
2. Tải M1 và funding từ 09/2019 đến 28/11/2025 (khoảng 3,3 triệu nến), rồi kiểm tra chất lượng.
3. Chạy J/K/L một lần trên tập phát triển.
4. Báo cáo kết quả.
5. Chỉ chạy holdout khi có lần duyệt mới.

## 11. Điều chưa xác minh
- Tần suất tín hiệu thực tế.
- Độ phủ dữ liệu lịch sử BTCUSDT perpetual trên Binance.
- Mức phí, độ trễ và trượt giá thực tế.
- Lịch sử dài của open interest.
- Các ngưỡng 0,10R, 1,2 và 12R là ngưỡng thử nghiệm do các bên đề xuất, không lấy từ nghiên cứu nào.
