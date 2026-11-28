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

**Kết quả dev** (28/11/2026, người dùng đã duyệt, chạy đúng một lần; chi tiết ở `reports/h4d1_dev.md`):
- **Dữ liệu:**
  - H1: 54.535/54.535 nến.
  - M1: thiếu đúng 1 phút vào ngày 08/09/2019, là ngày đầu tiên sàn mở hợp đồng này, trước giai đoạn phát triển.
  - Funding: 6.812 bản ghi, trong đó 4.536 bản ghi không có `markPrice` nên dùng giá đóng M1 thay thế.
- **Tín hiệu:** 508 tín hiệu trong giai đoạn phát triển.

| | Lệnh | Win | Kỳ vọng | Nhân đôi chi phí | PF | DD | Cửa sổ lãi | Lệnh/năm (trung vị) |
|---|---|---|---|---|---|---|---|---|
| J | 245 | 38,8% | +0,000R | −0,047R | 1,00 | 19,0R | 4/5 | 43 |
| K | 209 | 42,1% | −0,050R | −0,081R | 0,90 | 24,1R | 2/5 | 38 |
| L | 213 | 38,0% | +0,036R | −0,011R | 1,06 | 16,5R | 4/5 | 40 |

- **Cả ba trượt:**
  - Trượt điều kiện khả thi: dưới 50 lệnh/năm.
  - Kỳ vọng dưới 0,10R.
  - Profit factor dưới 1,2.
  - Kỳ vọng âm khi nhân đôi chi phí.
  - Riêng K còn trượt thêm điều kiện số cửa sổ có lãi.
- **Không có ứng viên.** Dừng nhánh H4/D1, holdout vẫn đóng.
- **Chẩn đoán, không dùng để quyết định:**
  - Cửa sổ 2022–2023 lỗ ở cả ba biến thể (−10 đến −14R).
  - Lệnh đóng do hết thời gian giữ vẫn có kỳ vọng dương (+0,29 đến +0,50R).
  - Lệnh LONG tốt hơn lệnh SHORT.

## 11. Hướng mới: đảo chiều sau cú sốc giá H2 (đăng ký trước, chờ người dùng duyệt)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi mạng ("fetch failed"). Vì Codex không thể tự kiểm tra trích dẫn của chính mình, Claude đảm nhận phần kiểm tra nguồn. Toàn văn ở `discussion_log_5_shock.md`.

**Vì sao chọn hướng này.** Các hướng được xếp hạng theo năm tiêu chí: có bằng chứng nghiên cứu, định nghĩa được thành quy tắc cơ học, có dữ liệu lịch sử, đủ số lệnh, và khác với các quy tắc EMA đã trượt. Kết quả:

| Hướng | Đánh giá |
|---|---|
| Đảo chiều sau cú sốc giá H2 | **Được chọn** |
| Liquidity sweep | Xếp thứ 2 |
| RSI | Xếp thứ 3 |
| Funding/OI | Xếp thứ 4 |
| Order block | Tạm bỏ: chưa có định nghĩa cơ học được thống nhất, nên chọn định nghĩa nào cũng đã là một tham số tự do |
| Liquidation cascade | Tạm bỏ: chưa xác minh được dữ liệu lịch sử. Bài báo bên dưới dùng chính cơ chế này để giải thích hiện tượng đảo chiều |

**Nguồn chính.** De Nicola, "On the Intraday Behavior of Bitcoin", tạp chí Ledger, tập 6, 2021. Claude đã đọc phần tóm tắt trên trang của tạp chí.
- **Đã xác nhận:** lợi suất BTC có tự tương quan âm ở khung 1, 2 và 4 giờ (giá có xu hướng đảo chiều), và cú biến động càng lớn thì đảo chiều càng mạnh.
- **Chưa xác minh:** khung giờ nào mạnh nhất, dữ liệu mẫu lấy từ sàn nào, và chiến lược có còn lời sau phí hay không. Lý do là không đọc được nội dung bản PDF.

**Quy tắc (một biến thể duy nhất):**
1. **Tạo nến H2:** gộp 2 nến H1 liên tiếp, mỗi nến H2 bắt đầu tính từ 00:00 UTC.
2. **Đo lợi suất của nến vừa đóng:** r = C_t/C_{t−1} − 1, trong đó C_t là giá đóng của nến H2 vừa đóng và C_{t−1} là giá đóng của nến H2 liền trước.
3. **Xác định cú sốc:** nến được tính là cú sốc khi |r| lớn hơn giá trị thứ 1.059 trong 1.080 giá trị |r| liền trước, xếp từ nhỏ đến lớn. Nói cách khác, |r| phải thuộc nhóm khoảng 2% lớn nhất trong 90 ngày qua.
4. **Hướng lệnh:** đánh ngược cú sốc. Giá giảm mạnh (r < 0) thì LONG, giá tăng mạnh (r > 0) thì SHORT.
5. **Vào lệnh:** tại giá mở của nến M1 bắt đầu 60 giây sau khi nến H2 đóng. Gọi giá này là E.
6. **Thoát lệnh:**
   - SL đặt cách E đúng 1R = E × |r|, tức bằng độ lớn của cú sốc.
   - Không đặt TP.
   - Nếu chưa chạm SL thì thoát tại giá mở của nến M1 thứ 120 phút sau khi vào. SL có hiệu lực đến hết phút liền trước đó.
   - Nếu giá nhảy qua SL thì khớp tại giá mở bất lợi.
7. **Quản lý vị thế:**
   - Mỗi lúc chỉ có một vị thế. Tín hiệu xuất hiện khi đang giữ lệnh sẽ bị bỏ qua.
   - Giới hạn lỗ trong ngày giữ như cũ (−4R).
8. **Chi phí:**
   - Phí 0,05% và trượt giá 0,02% mỗi chiều. Kịch bản stress nhân đôi hai khoản này.
   - Funding tính theo thời điểm thu. Nếu bản ghi thiếu `markPrice` thì dùng giá mở của nến M1 chứa thời điểm funding.

**Ngưỡng ở tập phát triển** (dùng lại 5 cửa sổ của nhánh H4/D1, giai đoạn 28/05/2020 → 28/11/2025). Cần đạt tất cả:
- ≥ 250 lệnh.
- Kỳ vọng ròng ≥ +0,10R/lệnh.
- Lãi ở ≥ 4/5 cửa sổ.
- Kỳ vọng vẫn dương khi nhân đôi chi phí.

**Báo cáo chẩn đoán (không dùng để quyết định):**
- Kỳ vọng tách theo thời điểm thoát lệnh: trước và sau ngày 12/07/2021 (ngày công bố bài báo). Lý do: hiện tượng bất thường trên thị trường thường yếu đi sau khi được công bố (McLean & Pontiff, Journal of Finance, 2016; nghiên cứu này làm trên cổ phiếu).
- Chi phí giao dịch quy ra R.

**Ngưỡng ở holdout [28/11/2025, 28/11/2026)**, chỉ chạy một lần và sau một lần duyệt riêng. Cần đạt tất cả:
- ≥ 50 lệnh.
- Kỳ vọng ≥ +0,10R/lệnh.
- Kỳ vọng vẫn dương khi nhân đôi chi phí.
- **Cận dưới một phía 95% của kỳ vọng > 0** (stationary bootstrap theo ngày, khối trung bình 7 ngày). Lần này đây là **điều kiện bắt buộc**, không chỉ là nhãn như nhánh H4/D1.

**Sổ khám phá.** Đây là lần thử thứ 13 trên cùng dữ liệu phát triển: trước đó đã có 11 biến thể EMA và 1 lượt chọn walk-forward. Vì vậy ngưỡng lần này chặt hơn nhánh H4/D1 (4/5 cửa sổ thay vì 3/5, cận dưới là điều kiện bắt buộc). Khả năng phát hiện được một lợi thế nhỏ là thấp, nên **kết quả khả năng cao nhất là trượt**, kể cả khi lợi thế thật sự tồn tại.

**Quy tắc dừng:**
- Trượt ở tập phát triển: holdout vẫn đóng.
- Trượt holdout: dừng hướng này.
- Qua cả hai: chạy giấy (chỉ gửi tín hiệu, không đặt lệnh thật).
- Mọi lần chạy đều cần người dùng duyệt.

**Kết quả dev** (28/11/2026, đã được người dùng duyệt, chạy đúng một lần; chi tiết ở `reports/shock_dev.md`):

| Chỉ số | Giá trị |
|---|---|
| Số tín hiệu | 527 |
| Số lệnh | 505 |
| Tỷ lệ thắng | 45,5% |
| Kỳ vọng ròng | −0,090R |
| Kỳ vọng khi nhân đôi chi phí | −0,138R |
| Profit factor | 0,58 |
| Drawdown tối đa | 47,9R |
| Cửa sổ có lãi | **0/5** |

- **Trượt 3 điều kiện:** kỳ vọng dưới 0,10R, số cửa sổ có lãi dưới 4/5, và kỳ vọng âm khi nhân đôi chi phí.
- **Không có ứng viên.** Dừng hướng này, holdout vẫn đóng.
- **Chẩn đoán:**
  - Lệnh đóng do hết 2 giờ gần như hòa vốn (+0,006R). Lệnh chạm SL mất trung bình −1,05R.
  - Chi phí chỉ chiếm 0,047R (trung vị), nên phí không phải nguyên nhân thua lỗ.
  - Kết quả trước ngày công bố bài báo: −0,050R. Sau ngày công bố: −0,103R.
  - Trên BTCUSDT perpetual giai đoạn 2020–2025, sau một cú sốc H2 giá không đảo chiều đủ mạnh để bù cho những lần đi tiếp.

## 12. Hướng mới: funding carry spot–perp (đăng ký trước, chờ người dùng duyệt)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi 429 và 503. Claude đảm nhận phần kiểm tra nguồn. Toàn văn ở `discussion_log_6_carry.md`.

**Đây là thay đổi về loại sản phẩm.** Bot không còn đưa tín hiệu LONG/SHORT đoán hướng giá. Thay vào đó, bot báo khi nào nên **mua BTC spot và short BTC perp cùng một lượng BTC**, giữ trong một tháng để thu phí funding.
- **Không phụ thuộc hướng giá:** lời lỗ từ việc BTC tăng hay giảm gần như triệt tiêu giữa hai chân. Phần lời chính là phí funding mà phe long trả cho phe short.
- **Lợi nhuận tỷ lệ với vốn bỏ ra.**
- **Rủi ro vẫn còn:**
  - Chênh lệch giá giữa spot và perp (basis).
  - Rủi ro sàn.
  - Rủi ro USDT mất giá so với USD.
  - Bị thanh lý chân perp nếu giá BTC tăng mạnh.
- **Cần người dùng duyệt việc thêm chân spot.** Nếu chỉ được giao dịch perp thì dừng nghiên cứu ở đây.

**Lý do chọn hướng này.**
- Đây là cơ chế khác hẳn các hướng trend và fade đã trượt.
- RSI, liquidity sweep và order block đều dựa vào mẫu hình giá, giống bản chất các lần thử trước.
- Nguồn tham khảo: He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures" (2022). Claude đã đọc phần tóm tắt trên arXiv. Bài viết cho thấy:
  - Giá perp lệch khỏi mức giá không chênh lệch nhiều hơn hẳn so với thị trường ngoại hối.
  - Một chiến lược đơn giản khai thác độ lệch này cho Sharpe cao, kể cả với mức phí cao nhất của Binance.
  - **Độ lệch này giảm dần theo thời gian.**
- **Chưa xác minh:** các con số cụ thể trong bài, và liệu chiến lược trong bài có đúng là carry spot–perp như ở đây hay không.

**Quy tắc (một biến thể):**
1. **Thời điểm xét:** 00:05 UTC ngày 28 mỗi tháng.
2. **Điều kiện vào lệnh:** cộng các kỳ funding đã quyết toán trong 28 ngày, kết thúc 1 giờ trước thời điểm xét. Nếu tổng **≥ 0,50%** thì mở vị thế. Nếu không thì giữ USDT (lãi 0%).
3. **Khối lượng:**
   - Mỗi chân có cùng lượng BTC, bằng 45% NAV chia cho giá đóng cao hơn của hai chân ở nến M1 mở lúc 00:04.
   - Phần vốn còn lại làm ký quỹ cho chân perp.
4. **Vào lệnh:** tại giá mở M1 lúc 00:06.
5. **Thoát lệnh:**
   - Đóng cả hai chân tại giá mở M1 lúc 23:59 UTC ngày 27 tháng sau.
   - Thoát sớm ở giá mở M1 kế tiếp nếu giá mark cao nhất làm vốn trong ví perp giảm xuống ≤ 25% giá trị danh nghĩa.
   - Cách dò: lọc trước bằng nến mark H1, sau đó dò chi tiết bằng mark M1 ở các giờ quan trọng.
   - Nếu có kỳ funding quyết toán trong phút đang kiểm tra thì dùng số dư thấp hơn (trước hoặc sau quyết toán).
6. **Chi phí:** mỗi chiều 0,07% cho perp, 0,12% cho spot (phí spot 0,10% là giả định). Funding tính theo dấu và giá mark của từng kỳ.
7. **Dữ liệu:** chỉ tải đúng những nến M1 mà quy tắc cần, kèm nến mark H1, giá đóng ngày để tính NAV, và tỷ giá USDT/USD lịch sử.

**Benchmark:** tiền mặt hưởng lãi theo DGS1MO (lãi suất trái phiếu kho bạc Mỹ kỳ hạn 1 tháng, lấy từ FRED). Lãi cộng dồn theo ngày trên toàn bộ NAV quy ra USD. Báo cáo thêm, chỉ để tham khảo:
- Lời lỗ tách theo funding, basis và chi phí.
- Tỷ lệ tháng có vị thế.
- Beta với BTC.
- Kết quả mua và giữ BTC.

**Ngưỡng ở tập phát triển (lần thử #14), dùng để sàng lọc.** Cần đạt tất cả:
- CAGR ròng vượt benchmark **≥ 2 điểm %/năm**.
- Vượt benchmark ở ≥ 3/5 cửa sổ.
- Không cửa sổ nào hụt benchmark quá 1 điểm %/năm.
- ≥ 24 cặp lệnh.
- Drawdown NAV theo ngày ≤ 5%.
- Không bị thanh lý lần nào.

**Ngưỡng ở holdout,** chạy đúng một lần và cần một lần duyệt riêng:
- Đạt cùng các ngưỡng lợi nhuận, drawdown và không thanh lý như trên, tính cho toàn kỳ.
- ≥ 6 cặp lệnh.

**Sửa đổi đăng ký (28/11/2026, người dùng duyệt, trước khi chạy và chưa xem bất kỳ kết quả nào):**
- Không có nguồn miễn phí nào cung cấp tỷ giá USDT/USD cho giai đoạn 28/05/2020 → 04/05/2021:
  - Coinbase chỉ có dữ liệu từ 04/05/2021.
  - Kraken chỉ có khoảng 720 ngày gần nhất.
  - Bitstamp không có dữ liệu năm 2020.
- Vì vậy giai đoạn này **coi 1 USDT = 1 USD và gắn cờ trong báo cáo**. Từ 04/05/2021 trở đi dùng giá đóng ngày USDT-USD của Coinbase.
- Nguồn dữ liệu còn lại đã kiểm tra đủ: spot từ 2019, mark H1 từ 23/12/2019, DGS1MO.

**Quy tắc dừng:**
- Thiếu dữ liệu cần thiết (độ phủ mark, tỷ giá USDT/USD; **chưa xác minh**): dừng trước khi chạy.
- Trượt ngưỡng: dừng và lưu kết quả nghiên cứu.
- Qua cả hai: chạy giấy với tín hiệu mô phỏng.

**Kết quả dev** (28/11/2026, đã được duyệt, chạy đúng một lần; chi tiết ở `reports/carry_dev.md`):
- **Mức độ tham gia:** có vị thế ở 39/66 tháng (59%). Một lần thoát sớm vì ví perp giảm xuống ≤ 25% (19/02/2021, khi BTC tăng mạnh). Không có lần thanh lý nào.
- **Lợi nhuận:** CAGR 4,11% so với tiền mặt (DGS1MO) 2,97%. **Chỉ vượt +1,14 điểm %/năm**, dưới mức yêu cầu 2 điểm %.
- **Vượt tiền mặt ở 1/5 cửa sổ**, với chênh lệch so với tiền mặt (điểm %/năm) từng cửa sổ lần lượt là:
  - +12,0 (05/2020 → 11/2021)
  - −1,33
  - −4,73
  - −1,49
  - −3,70
- **Rủi ro rất thấp:** drawdown NAV theo ngày 0,79%, beta với BTC +0,001. Chiến lược trung lập với giá BTC đúng như thiết kế.
- **Nguồn lời lỗ** (tính trên NAV ban đầu khoảng 1): funding +0,330, chênh lệch giá spot–perp −0,002, chi phí −0,080.
- **Trượt 3 ngưỡng:**
  - Mức vượt benchmark dưới 2 điểm %/năm.
  - Vượt tiền mặt ở ít hơn 3/5 cửa sổ.
  - Có cửa sổ hụt tiền mặt quá 1 điểm %/năm.
- **Không có ứng viên.** Dừng hướng này, holdout vẫn đóng.
- **Chẩn đoán:** gần như toàn bộ lợi nhuận đến từ giai đoạn funding rất cao 2020–2021. Từ 2022 trở đi, funding thấp hơn trong khi lãi suất tiền mặt tăng lên 4–5%, nên chiến lược thua tiền mặt. Điều này khớp với nhận định của He và cộng sự rằng độ lệch giá perp giảm dần theo thời gian.

## 13. Kết hợp với day-trader-skill (đăng ký trước, chờ người dùng duyệt)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi 429, 503 và lỗi mạng. Toàn văn ở `discussion_log_7_combined.md`.

**Học được từ repo day-trader-skill:**
- **Giữ lại:** lớp an toàn cho việc đặt lệnh, gồm ba cổng xác nhận cho mỗi lệnh:
  1. Bộ kiểm tra rủi ro PASS đúng fingerprint của lệnh đó.
  2. Người dùng gõ chữ `yes` rõ ràng cho riêng lệnh đó.
  3. Quyền thực thi được cấp đúng một lần.

  Cùng với đó là các thói quen: mặc định chạy giấy (paper), đặt giới hạn cứng, phiếu lệnh viết bằng lời dễ hiểu, cảnh báo và nhật ký.
- **Bỏ:** Time Machine. Nó bốc từng nến một cách độc lập, làm mất sự phụ thuộc giữa các nến liên tiếp, nên không đo được lợi thế của chiến lược.
- **Mượn để kiểm tra:** setup nổi bật nhất của repo là ORB (phá vỡ vùng giá mở cửa). Setup này sẽ được kiểm tra theo chuẩn của dự án này.

**Thứ tự (kiểm tra trước, xây dựng sau):**
1. ORB lần thử #15 trên tập phát triển.
2. Nếu qua, chạy holdout đúng một lần.
3. Nếu qua, mới xây luồng tín hiệu tối thiểu: tín hiệu → phiếu → Telegram → nhật ký paper, có các cổng an toàn của repo.
4. Chạy paper 12 tháng, ngày đánh giá khóa trước khi bắt đầu.

Nếu trượt ở bất kỳ bước nào thì dừng ORB và giao báo cáo nghiên cứu. Nếu người dùng muốn, có thể thêm một công cụ tính khối lượng lệnh và nhật ký (không có tín hiệu). Đặt lệnh thật cần một lần phê duyệt riêng và phải qua đủ ba cổng.

**Quy tắc ORB:**
- **Phạm vi:** BTCUSDT perp trên Binance, chỉ LONG (mô phỏng), tối đa một cơ hội cho mỗi phiên NYSE đủ giờ.
- **Vùng giá:** đỉnh và đáy trong khoảng 09:30 đến trước 09:45 giờ New York (tự xử lý chuyển đổi giờ mùa hè).
- **Kích hoạt:** nến M5 đầu tiên đóng cửa trên đỉnh vùng, trong khoảng 09:50–10:30. Mốc 10:30 là giả thuyết, chưa có bằng chứng đây là mốc tối ưu.
- **Vào lệnh:** tại giá mở M1 sau một phút chờ. Nếu giá mở đó đã quay về bằng hoặc dưới đỉnh vùng thì bỏ phiên.
- **Thoát lệnh:**
  - Stop ở trung điểm của vùng giá.
  - Target cách giá khớp đúng 1R.
  - Nếu chưa chạm stop hay target thì thoát tại giá mở lúc 15:55.
- **Mô phỏng:** dùng nến M1. Nếu stop và target chạm cùng nến thì tính là stop. Có xử lý gap, phí taker hai chiều, trượt giá và funding.

**Lịch giao dịch:**
- Dùng lịch chính thức của NYSE/ICE. Lấy phiên đủ giờ, loại các ngày đóng cửa sớm.
- Dữ liệu SPY từ Yahoo chỉ dùng để phát hiện chỗ lệch giữa hai nguồn.
- Có test cho các ngày đặc biệt:
  - 29/11/2024: đóng cửa sớm lúc 13:00.
  - 09/01/2025: nghỉ quốc tang.
  - 20/06/2022: nghỉ Juneteenth.
  - Các ngày chuyển đổi giờ mùa hè (DST).

**Ngưỡng ở tập phát triển** (5 cửa sổ cũ). Cần đạt tất cả:
- ≥ 200 lệnh.
- Kỳ vọng ròng ≥ +0,05R/lệnh.
- Dương ở ≥ 4/5 cửa sổ.
- Vẫn dương khi nhân đôi trượt giá.

Báo cáo thêm: chi phí quy ra R (lợi nhuận gộp, lợi nhuận ròng, chi phí ở trung vị p50 và p90). Vùng giá 15 phút cho stop rất gần, nên chi phí có thể chiếm 0,3–0,5R mỗi lệnh (chưa xác minh).

**Ngưỡng ở holdout và ở kỳ paper.** Mỗi kỳ cần đạt tất cả:
- ≥ 99% số phiên có đủ dữ liệu.
- ≥ 100 lệnh.
- Drawdown ≤ 15R.
- Cận dưới một phía 95% của R ròng/lệnh > 0 (bootstrap theo khối 5 phiên).
- Vẫn dương khi nhân đôi trượt giá.

Nếu không đủ mẫu thì ghi là "chưa đủ bằng chứng".

**Về mục tiêu 10 USD/ngày:**
- Tương đương 3.650 USD/năm.
- Lấy mức carry vượt tiền mặt +1,14 điểm %/năm làm minh họa: cần khoảng 320.000 USD vốn.
- Bằng chứng hiện có không đủ để dự báo thu nhập. Mục tiêu này vẫn chỉ là mục tiêu nghiên cứu.

**Kết quả dev** (28/11/2026, đã được duyệt, chạy đúng một lần; chi tiết ở `reports/orb_dev.md`):
- **Lịch giao dịch:** 1.374 phiên đủ giờ, độ phủ dữ liệu 100%. Lịch không lệch ngày nào so với dữ liệu ngày của SPY. Ngày đóng cửa sớm của 2020–2021 chưa có nguồn chính thức (đã gắn cờ).
- **Phân loại phiên:** 528 phiên có lệnh, 740 phiên không kích hoạt, 106 phiên giá quay về vùng trước lúc vào lệnh.
- **Kết quả 528 lệnh:**
  - Win 47,3%.
  - **Kỳ vọng −0,335R/lệnh.**
  - Khi nhân đôi trượt giá: −0,430R.
  - Profit factor 0,50.
  - Drawdown 180,6R.
  - Âm ở cả **0/5** cửa sổ.
- **Nguyên nhân:**
  - Lợi nhuận gộp gần như đúng bằng 0 (**−0,001R**): khi chưa tính phí, ORB trên BTC đúng là tung đồng xu.
  - Chi phí chiếm 0,28R ở trung vị và 0,59R ở p90, vì vùng giá 15 phút chỉ rộng khoảng 0,6% (trung vị). Dự đoán chi phí 0,3–0,5R mỗi lệnh ở phần đăng ký là đúng.
  - Lệnh chạm stop lỗ −1,29R, nặng hơn −1R vì phải cộng phí.
- **Không có ứng viên.** Dừng ORB, holdout vẫn đóng, không xây luồng tín hiệu.

## 14. Hướng #16: điều chỉnh tỷ trọng BTC theo biến động (đăng ký trước, chờ người dùng duyệt)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi 503 và lỗi mạng. Toàn văn ở `discussion_log_8_voltarget.md`.

**Đây là công cụ quản lý rủi ro, không phải tín hiệu kiếm lời.**
- **Lý do chọn hướng này:** qua 15 lần thử, mọi tín hiệu đoán giá đều cho lợi nhuận gộp gần bằng 0. Vì vậy câu hỏi lần này là: giữ cùng mức tiếp xúc BTC trung bình, nhưng giảm tỷ trọng khi thị trường biến động mạnh, thì có cắt được drawdown mà không mất quá nhiều lợi nhuận không?
- **Nguồn tham khảo:** Liu, Tsyvinski & Wu (2022); một nghiên cứu lặp lại chiến lược momentum trên perp của Binance; một ghi chú của Bloomberg về volatility targeting. Các nguồn này do Codex trích dẫn, **Claude chưa kiểm tra lại**. Gemini không truy cập được.

**Quy tắc (một biến thể, 3 tham số đặt sẵn theo thông lệ, không tối ưu trên dữ liệu):**
- **Dữ liệu:** BTCUSDT spot D1 của Binance (dùng lịch sử từ 2019-09 để tính tín hiệu).
- **Lịch cân bằng:** mỗi thứ Hai, tại giá mở cửa D1 (UTC).
- **Tỷ trọng BTC:** w = min(1; 0,30/σ̂). σ̂ là độ lệch chuẩn mẫu của 30 lợi suất log theo ngày, tính đến hết thứ Bảy, nhân √365. Nếu σ̂ = 0 thì w = 1.
- **Phần còn lại:** giữ USDT, lãi 0%.
- **Chi phí:** phí spot 0,10% mỗi chiều (Claude sửa từ 5 bp mà Codex đề xuất, để khớp với giả định đã dùng ở vòng carry) và trượt giá 2 bp mỗi chiều.
- **Bắt đầu và kết thúc mỗi kỳ:** khởi đầu bằng USDT vào thứ Hai đầu tiên của kỳ, tất toán tại giá đóng D1 cuối kỳ.

**Đối chứng:**
- **Chuẩn tĩnh (để chấm đạt/trượt):** tỷ trọng cố định bằng trung bình các tỷ trọng mục tiêu thứ Hai trên tập phát triển. Khóa con số này cho cả hai kỳ, cân bằng cùng lịch, cùng chi phí. Báo cáo cả tỷ trọng BTC thực tế bình quân của hai bên.
- **Tham chiếu (không dùng để chấm):** mua và giữ 100% BTC.

**Ngưỡng, áp dụng cho từng kỳ:** tập phát triển trước; nếu đạt mới chạy holdout đúng một lần, cần duyệt riêng. Cần đạt tất cả:
- Drawdown tối đa (theo NAV cuối ngày) giảm ít nhất 25% tương đối so với chuẩn tĩnh.
- CAGR ròng thấp hơn chuẩn tĩnh không quá 2 điểm %/năm.
- Sharpe ròng (theo ngày, năm hóa bằng √365) ít nhất bằng chuẩn tĩnh.

**Chỉ báo cáo, không dùng để chấm:** sai số bám mục tiêu biến động 30%, tính theo các khối 28 ngày.

**Quy tắc dừng:**
- Trượt bất kỳ ngưỡng nào: dừng biến thể này, bot chỉ còn vai trò theo dõi rủi ro.
- Qua cả hai kỳ: bot gửi tín hiệu tỷ trọng mô phỏng, do người dùng duyệt.
- Kể cả khi đạt, đây **không phải** nguồn thu nhập 10 USD/ngày. Lợi nhuận vẫn phụ thuộc vào việc giá BTC tăng hay giảm.

**Kết quả dev** (28/11/2026, đã được duyệt, chạy đúng một lần; chi tiết ở `reports/voltarget_dev.md`):

Kỳ đánh giá: 01/06/2020 → 27/11/2025, gồm 287 lần cân bằng vào thứ Hai. Tỷ trọng mục tiêu trung bình là 0,617.

| | CAGR ròng | Drawdown tối đa | Sharpe | Biến động năm |
|---|---|---|---|---|
| Theo biến động | 34,6% | 54,6% | 1,04 | 34,0% |
| Chuẩn tĩnh (0,62) | 32,9% | 57,3% | 0,97 | 35,9% |
| Mua và giữ 100% BTC | 49,0% | 76,6% | 0,97 | 58,4% |

- **So với chuẩn tĩnh, theo từng ngưỡng:**
  - CAGR cao hơn 1,69 điểm % (**đạt**).
  - Sharpe cao hơn 0,07 (**đạt**).
  - Drawdown chỉ còn 95% của chuẩn tĩnh, trong khi ngưỡng yêu cầu ≤ 75% (**trượt**).
- **Không có ứng viên.** Holdout vẫn đóng.
- **Chẩn đoán:**
  - Phần lớn mức giảm drawdown so với giữ 100% BTC (từ 76,6% xuống 57,3%) đến từ việc **nắm ít BTC hơn**, không đến từ việc canh thời điểm theo biến động.
  - Biến động thực tế bám sát mục tiêu 30%: trung vị 31,1%, sai số tuyệt đối trung bình 7,2%. Chỉ số này chỉ để báo cáo, không dùng để chấm.

## 15. Lần thử #17: W02 Donchian 20/10 trong cẩm nang (đăng ký trước, chờ người dùng duyệt)
Thảo luận giữa Codex (đủ 3/3 lượt) và Claude (đủ 3/3 lượt). Gemini bị bỏ qua vì lỗi 503 và lỗi mạng. Toàn văn ở `discussion_log_9_donchian.md`.

**Lý do chọn:** trong các chiến lược của `cam_nang_chien_luoc_trading.md`, W02 là cách kiểm tra rõ ràng nhất cho một chẩn đoán từ các lần thử trước. Ở nhánh H4/D1, chỉ những lệnh đóng do hết thời gian giữ mới có lãi. Điều đó gợi ý rằng TP cố định và giới hạn thời gian giữ đã cắt mất những lệnh thắng lớn.
- **Đặc điểm của W02:** không đặt TP, thoát theo kênh giá. Tín hiệu theo khung D1 nên chi phí rất nhỏ so với biên độ dao động trong ngày.
- **Nguồn tham khảo (do Codex trích dẫn, chưa kiểm tra lại):**
  - Bộ quy tắc Turtle 20/10, theo sách của Curtis Faith.
  - Hudson & Urquhart: các quy tắc breakout xếp hạng tốt trong mẫu nhưng **cho lợi suất âm ngoài mẫu** trên BTC. Vì vậy kỳ vọng nên đặt thấp.

**Quy tắc (một biến thể):**
- **Thị trường và vốn:** BTCUSDT spot trên Binance, chỉ mua (long). Mỗi lúc một vị thế, mỗi lần mua dùng 100% tiền khả dụng (đã tính phí). USDT nhàn rỗi lãi 0%.
- **Chi phí:** phí 0,10% và trượt giá 0,02% mỗi chiều.
- **Vào lệnh:** đang đứng ngoài, nếu giá đóng D1 (UTC) cao hơn đỉnh cao nhất của 20 nến D1 trước đó thì mua tại giá mở nến M1 lúc 00:01 hôm sau. E là giá mua sau trượt giá.
- **Stop ban đầu:** S₀ = max(E − 2·ATR20; đáy thấp nhất của 10 nến D1 đã đóng). ATR20 là trung bình cộng của 20 true range, tính đến hết nến tín hiệu. Nếu giá mở lúc vào lệnh ≤ S₀ thì bỏ tín hiệu.
- **Nâng stop:** mỗi 00:00 UTC, nếu đáy thấp nhất của 10 nến D1 vừa đóng cao hơn stop hiện tại thì nâng stop lên mức đó.
- **Thoát lệnh:** tính từ phút vào lệnh, khi low của M1 chạm stop thì bán tại min(giá mở của phút đó; stop), sau đó trừ trượt giá và phí. Không có TP; giữ đến khi chạm stop.

**Sửa đổi đăng ký** (28/11/2026, người dùng duyệt, trước khi chạy và chưa xem kết quả):
- **Vấn đề:** M1 spot thiếu 1.655 phút, nằm trong 11 khoảng trống dài 1 đến 4,7 giờ (khoảng cuối là ngày 24/03/2023). Tải lại thì Binance vẫn trả về 0 nến, nhiều khả năng sàn ngừng giao dịch trong lúc đó (nguyên nhân chưa xác minh).
- **Cách xử lý:** coi các khoảng trống này là thời gian không giao dịch được.
  - Nến D1 dựng từ các phút có dữ liệu.
  - Việc kiểm tra stop chỉ xét những phút có dữ liệu.
  - Các ngày thiếu phút và các lệnh giữ qua những ngày đó được gắn cờ trong báo cáo.

**Dữ liệu:** M1 spot tải qua REST klines của Binance, từ 07/05/2020 (để có dữ liệu khởi tạo chỉ báo) đến 28/11/2025. Kiểm tra nến thiếu, trùng và sai trước khi chấm. Nếu còn lỗi thì dừng.

**Benchmark:** mua và giữ 100% BTC spot, mua tại giá mở M1 lúc 00:01 ngày đầu của mỗi pha. Cùng chi phí, định giá theo NAV cuối mỗi ngày.

**Ngưỡng ở tập phát triển** (chạy liên tục qua 5 cửa sổ, lệnh tính vào cửa sổ của ngày thoát). Cần đạt tất cả:
- Số lệnh đóng: ≥ 9 trong cửa sổ 18 tháng đầu, ≥ 6 trong mỗi cửa sổ 12 tháng.
- Lãi ròng ở ≥ 4/5 cửa sổ. Năm 2022 là năm giảm dài, nên riêng ngưỡng này có thể làm hỏng kết quả.
- CAGR ròng > 0.
- Calmar (CAGR chia drawdown tối đa) cao hơn benchmark ít nhất 0,25 điểm.
- Drawdown tối đa ≤ 75% drawdown của benchmark.

Ước lượng tham khảo từ lần chạy trước: benchmark có Calmar khoảng 0,64 và drawdown khoảng 76,6%. Như vậy chiến lược cần Calmar khoảng 0,89 trở lên và drawdown khoảng 57% trở xuống. Sẽ tính lại chính xác khi chạy.

**Báo cáo thêm (không dùng để chấm):** số lệnh, win rate, lãi/lỗ trung bình theo R (R = E − S₀), tỷ lệ thời gian có vị thế, và phần lãi đến từ 3 lệnh lớn nhất.

**Holdout [28/11/2025, 28/11/2026):** chỉ chạy đúng một lần, cần duyệt riêng, và chỉ khi tập phát triển đạt. Cần ≥ 6 lệnh đóng và đạt cùng các ngưỡng CAGR, Calmar, drawdown như trên.

**Quy tắc dừng:**
- Thiếu mẫu: ghi "chưa đủ dữ liệu".
- Trượt ngưỡng: dừng.
- Qua cả hai: chỉ đủ để cân nhắc chạy mô phỏng tín hiệu tiếp.

**Kết quả dev** (28/11/2026, chạy đúng một lần theo đăng ký đã sửa; chi tiết ở `reports/donchian_dev.md`):

| | CAGR ròng | Drawdown tối đa | Calmar |
|---|---|---|---|
| Donchian 20/10 | 35,2% | 42,0% | 0,84 |
| Mua và giữ BTC | 51,7% | 76,6% | 0,67 |

- **Thống kê lệnh:** 37 lệnh, win 45,9%. Lệnh thắng trung bình +3,54R, lệnh thua trung bình −0,89R, **kỳ vọng +1,14R/lệnh**. Thời gian có vị thế 35%.
- **Kết quả theo từng ngưỡng:**
  - CAGR > 0: **đạt**.
  - Drawdown 42,0% ≤ 75% của benchmark (57,5%): **đạt**.
  - Lãi ở 4/5 cửa sổ: **đạt**.
  - Calmar chỉ cao hơn benchmark 0,17, trong khi cần ≥ 0,25: **trượt**.
  - Cửa sổ 11/2021–11/2022 chỉ có 5 lệnh đóng, trong khi cần ≥ 6: **trượt**.
- **Không có ứng viên.** Holdout vẫn đóng.
- **Chẩn đoán:**
  - Đây là lần thử **gần đạt nhất** trong 17 lần.
  - Lợi nhuận rất tập trung: 3 lệnh lớn nhất đóng góp +3,785 trên tổng +4,257 (khoảng 89%).
  - 5 lệnh giữ qua những ngày thiếu dữ liệu (đã gắn cờ) đóng góp +2,775.
  - Kết quả này khớp với chẩn đoán trước đó rằng để lệnh thắng chạy dài là quan trọng. Nhưng vì phụ thuộc vào vài lệnh lớn nên kết quả mong manh.

## 16. Chạy giấy Donchian 20/10 trên dữ liệu forward (đăng ký trước ngày 28/11/2026, trước khi có tín hiệu nào)
Người dùng chọn hướng này sau khi Donchian trượt ở dev. **Chạy giấy không xác nhận được rằng chiến lược có lợi thế**; nó chỉ trả lời câu hỏi: trên dữ liệu mới, kết quả có đi theo đúng hướng của dev hay không.

- **Quy tắc:** đúng y như mục 15, dùng **cùng hàm `donchian.simulate`** với backtest, không chỉnh sửa gì.
- **Thời gian:** bắt đầu bằng tiền mặt từ ngày **28/11/2026 00:00 UTC**. Tín hiệu đầu tiên có thể xuất hiện khi nến D1 ngày 28/11 đóng. Ngày đánh giá được chốt là **28/11/2027 00:00 UTC**.
- **Dữ liệu:** M1 BTCUSDT spot, tải tăng dần qua REST. Mỗi lần bot chạy, nội dung tin nhắn được ghi thêm vào `paper/journal.md` cùng thời điểm chạy, để chứng minh tín hiệu được ghi lại trước khi lệnh giả lập được khớp.
- **Tiêu chí lúc đánh giá:** giống ngưỡng holdout ở mục 15. Cần đạt tất cả:
  - ≥ 6 lệnh đóng.
  - CAGR ròng > 0.
  - Calmar cao hơn mua và giữ BTC ít nhất 0,25.
  - Drawdown ≤ 75% của mua và giữ.

  Dưới 6 lệnh thì ghi "chưa đủ dữ liệu". Với chỉ khoảng 7 lệnh mỗi năm, kể cả khi đạt thì đây vẫn chỉ là bằng chứng yếu.
- **Không đặt lệnh thật.** Bot chỉ gửi tín hiệu. Muốn chạy bằng tiền thật thì phải có quyết định riêng của người dùng, và phải qua đủ ba cổng an toàn ở mục 13.

## 17. Kế hoạch: có nên thử thêm các phương pháp phổ biến? (thảo luận 10, chưa chạy)
Codex đủ 3/3 lượt, Gemini 1/3 lượt (lượt 2 và 3 bị lỗi mạng), Claude 3/3 lượt. Toàn văn ở `discussion_log_10_methods.md`.

**Kết luận chung: chỉ đáng thử thêm MỘT cấu hình, sau đó dừng tìm kiếm dù kết quả ra sao.**
- **Lý do:** đã thử 17 lần và đều trượt. Thử thêm nhiều phương pháp trên cùng dữ liệu BTC thì giá trị thấp, và dễ "tìm thấy" một kết quả đẹp chỉ nhờ may mắn.
- **Giá trị chính của lần thử này:** trả lời câu hỏi của người dùng về hỗ trợ/kháng cự, signal có TP cố định và lý do rõ ràng, bằng bằng chứng thay vì bằng ý kiến.
- **Chạy giấy Donchian vẫn giữ nguyên,** đánh giá đúng lịch vào ngày 28/11/2027.

**Các phương án bị loại:**
- Donchian chiều SHORT: ở J/K/L lệnh LONG tốt hơn SHORT. Gemini nhận định SHORT theo breakout trên crypto có kỳ vọng âm nặng (chưa có nguồn).
- Bollinger khung H1: chi phí tính theo R quá cao ở khung H1, trong khi các lần thử trước (ORB, đánh ngược cú sốc H2) đều cho lợi nhuận gộp gần 0.
- Xác nhận trên ETH/SOL: hai đồng này tương quan cao với BTC (con số cụ thể chưa xác minh). Tối đa chỉ dùng để báo cáo phụ, không dùng làm ngưỡng chấm.

**Cấu hình đề xuất: fade đỉnh/đáy ngày trước trên H4, BTCUSDT perp.**
- **Mốc giá:** H, L, C là đỉnh, đáy, giá đóng của ngày UTC liền trước, tính theo giờ **mở** của nến H4. PP = (H + L + C)/3.
- **LONG:** đáy nến H4 xuyên xuống dưới L, và nến đóng trong khoảng (L; PP).
- **SHORT:** đỉnh nến H4 xuyên lên trên H, và nến đóng trong khoảng (PP; H).
- Bỏ qua nến xuyên cả hai biên.
- **Entry:** giá mở M1 kế tiếp, nếu giá vẫn còn trong khoảng tương ứng.
- **SL:** L − ATR với lệnh LONG, H + ATR với lệnh SHORT. ATR là Wilder(14) khung H4 tại thời điểm có tín hiệu.
- **TP:** cố định tại PP.
- **Quản lý lệnh:** tối đa một vị thế. Nếu SL và TP chạm cùng một phút thì tính là SL. Có tính phí, trượt giá và funding.
- **Không nhìn trước dữ liệu:** H, L, C đã biết từ 00:00 UTC; entry nằm sau thời điểm nến đóng (Claude kiểm tra bằng cách đọc định nghĩa).
- **Mỗi signal ghi rõ:** lý do (H, L, PP, ATR, giá đóng của nến), Entry, SL, TP và R:R dự kiến.

**Ngưỡng ở tập phát triển** (một lượt chạy BTC, 5 cửa sổ cũ). Cần đạt tất cả:
- ≥ 200 lệnh.
- Kỳ vọng ròng ≥ +0,10R/lệnh.
- Dương ở ≥ 4/5 cửa sổ.
- Vẫn dương khi nhân đôi phí và trượt giá.

Báo cáo thêm, không dùng để chấm: chi phí quy ra R, phân bố R:R dự kiến (|TP − Entry| / |Entry − SL|), kỳ vọng theo 3 nhóm R:R, winrate.

**Holdout BTC [28/11/2025, 28/11/2026):** chỉ chạy đúng một lần, khi tập phát triển đạt và dự kiến đủ mẫu. Cần đạt tất cả:
- ≥ 60 lệnh.
- Kỳ vọng ròng ≥ +0,10R/lệnh.
- Drawdown ≤ 15R.
- Cận dưới một phía 95% của kỳ vọng > 0 (stationary bootstrap theo ngày UTC, khối trung bình 7 ngày).

**Hai câu hỏi người dùng phải trả lời trước khi đăng ký chính thức:**
- (a) Có lấy kỳ vọng mỗi lệnh làm thước đo chính (winrate chỉ báo cáo) không, hay muốn thêm một mức winrate tối thiểu?
- **Người dùng đã trả lời (a), 28/11/2026:** lấy kỳ vọng mỗi lệnh làm thước đo chính, winrate chỉ báo cáo, không đặt sàn winrate.
- (b) TP cố định có bắt buộc không? Lưu ý: bằng chứng từ Donchian cho thấy chính việc thoát lệnh theo kiểu dời stop mới tạo ra lợi thế.

**Quy tắc dừng cả chương trình:**
- Dừng nếu tập phát triển trượt, nếu dự kiến thiếu mẫu, hoặc ngay sau khi đã chạy holdout.
- Nếu ứng viên đạt, chỉ chuyển sang chạy giấy.
- Chỉ mở vòng nghiên cứu mới khi có giả thuyết mới **và** dữ liệu mới để xác nhận.

**Kết quả dev, lần thử #18** (28/11/2026, đã được duyệt, chạy đúng một lần; chi tiết ở `reports/pdfade_dev.md`):
- **Số lệnh:** 1.906 tín hiệu, sau khi áp quy tắc một vị thế còn 1.210 lệnh.
- **Kết quả:**
  - **Winrate 64,4%, nhưng kỳ vọng −0,056R/lệnh.**
  - Khi nhân đôi chi phí: −0,128R.
  - Profit factor 0,83, drawdown 69,7R.
  - Dương ở **1/5** cửa sổ.
- **Nguyên nhân:**
  - Lệnh thắng trung bình +0,43R, lệnh thua trung bình −0,93R.
  - R:R dự kiến (trung vị) chỉ 0,49, vì TP tại PP nằm gần giá vào.
  - Chi phí không phải nguyên nhân chính: chỉ 0,066R ở trung vị.
  - Nhóm R:R thấp có winrate 73,8% nhưng kỳ vọng vẫn âm (−0,038R).
- **Trượt 3 ngưỡng.** Theo quy tắc dừng đã đăng ký: **dừng tìm kiếm**, holdout vẫn đóng. Chạy giấy Donchian vẫn tiếp tục.
- **Bài học:** đây là minh họa rõ nhất cho việc winrate cao không đồng nghĩa với có lãi.

## 18. Điều chưa xác minh
- Tần suất tín hiệu thực tế.
- Độ phủ dữ liệu lịch sử BTCUSDT perpetual trên Binance.
- Mức phí, độ trễ và trượt giá thực tế.
- Lịch sử dài của open interest.
- Các ngưỡng 0,10R, 1,2 và 12R là ngưỡng thử nghiệm do các bên đề xuất, không lấy từ nghiên cứu nào.

## 19. Kế hoạch đa thị trường theo khung 9 bước: 4 luật spot/ETF + 4 luật futures (thảo luận 11 và 12, chưa chạy, chờ người dùng duyệt)
- **Nguồn:** thảo luận 11 (spot/ETF) và 12 (futures). Codex đủ 3/3 lượt mỗi thảo luận, **Gemini bị bỏ qua** (hết quota trong ngày, 0/3 lượt), Claude 3/3 lượt. Toàn văn ở `discussion_log_11_multimarket.md` và `discussion_log_12_futures.md`.
- **Viết lại (28/11/2026):** người dùng yêu cầu trình bày lại theo khung 9 bước (Market Regime → HTF Bias → POI → Setup → Entry Trigger → Risk Management → Trade Management → Exit Strategy → Backtest & Journal). **Luật không thay đổi.** Bước nào luật không dùng thì ghi "không dùng", vì thêm thành phần sẽ thêm tham số và thêm phép thử.

**Yêu cầu của người dùng (28/11/2026):**
- Giao dịch ngoài BTC: cổ phiếu Mỹ, cổ phiếu Việt Nam, ETF/chỉ số, vàng qua token Binance, altcoin.
- **Mỗi thị trường một luật riêng.**
- Thêm futures (crypto perp Binance và ES/NQ/GC), cả long lẫn short, có đòn bẩy (chưa nói mức), vẫn giữ 4 luật spot/ETF.

**Tám luật, đăng ký cùng lúc trước lần dev đầu tiên.** Hiệu quả của cả tám **chưa xác minh**.

| Mã | Ký hiệu | Chiều | Dev bắt đầu | Giai đoạn |
|---|---|---|---|---|
| ETHUSDT spot | S1 | Mua hoặc tiền mặt | 01/01/2020 | A |
| PAXGUSDT spot | S2 | Mua hoặc tiền mặt | 01/01/2021 | A |
| SPY | S3 | Mua hoặc tiền mặt | 01/01/2010 | B |
| E1VFVN30 | S4 | Mua hoặc tiền mặt | 01/01/2016 | B |
| ETHUSDT perp (USDⓈ-M) | F1 | Long/short | 01/01/2020 | A |
| ES | F2 | Long/short | 01/01/2018 | B |
| NQ | F3 | Long/short | 01/01/2018 | B |
| GC | F4 | Long/short | 01/01/2018 | B |

### Bước 01. Market Regime
- **Không dùng ở cả 8 luật.** Luật vào và ra không phụ thuộc trạng thái thị trường.
- **Lý do:** lần thử #16 (điều chỉnh tỷ trọng theo biến động) chỉ giảm drawdown 5% so với chuẩn tĩnh, trong khi ngưỡng yêu cầu là 25%. Mỗi bộ lọc regime cần ngưỡng riêng, và mỗi biến thể là một phép thử mới.
- **Chỉ báo cáo (không dùng để chấm):** kết quả tách theo năm và theo 4 đoạn của dev, để thấy luật tốt hay xấu ở giai đoạn nào.

### Bước 02. HTF Bias (khung lớn)
| | Bias | Kết quả |
|---|---|---|
| S1 | Lợi suất 28 ngày của ETHBTC | Dương thì giữ ETH, ngược lại tiền mặt |
| S2 | Không có bước riêng | Hướng do breakout ở bước 03 quyết định |
| S3 | Giá đóng điều chỉnh so với SMA100 phiên | Trên thì giữ SPY, ngược lại tiền mặt |
| S4 | Không dùng | Luật bắt nhịp hồi ngắn hạn, không theo xu hướng |
| F1 | Lợi suất 28 ngày của giá perp | Dương thì long, âm thì short, bằng 0 thì tiền mặt |
| F2 | Giá đóng phiên so với SMA100 phiên | Trên thì long, dưới thì short, bằng thì tiền mặt |
| F3 | Lợi suất 63 phiên | Dương thì long, âm thì short, bằng 0 thì tiền mặt |
| F4 | Không có bước riêng | Hướng do breakout ở bước 03 quyết định |

### Bước 03. POI (vùng giá)
- **S2 và F4:**
  - Đỉnh và đáy của 55 phiên D1 trước là mức vào lệnh.
  - Đáy 20 phiên (với long) và đỉnh 20 phiên (với short) là mức thoát.
- **S1, S3, S4, F1, F2, F3:** không dùng.
- **Lý do không thêm POI:** lần thử #18 (fade đỉnh/đáy ngày trước, TP tại pivot) có win rate 64,4% nhưng kỳ vọng −0,056R/lệnh.

### Bước 04. Setup (thời điểm xét điều kiện)
| | Setup |
|---|---|
| S1, F1 | Cuối Chủ nhật UTC |
| S3, F2, F3 | Đóng phiên cuối tuần (NYSE với S3, CME với F2/F3) |
| S2 | Mỗi lần nến D1 đóng: đang tiền mặt và giá đóng trên đỉnh 55 ngày trước |
| F4 | Mỗi lần nến D1 đóng: giá đóng trên đỉnh hoặc dưới đáy 55 phiên trước |
| S4 | Cuối tuần, khi đang giữ tiền mặt và lợi suất điều chỉnh 5 phiên ≤ −3% |

### Bước 05. Entry Trigger
- **Không có trigger ở khung nhỏ.** Lệnh vào tại giá mở ngay sau setup.
  - **Crypto (S1, S2, F1):** giá mở M1 lúc 00:01 UTC ngày kế tiếp.
  - **Cổ phiếu, ETF, futures (S3, F2, F3, F4):** giá mở phiên kế tiếp theo lịch sàn.
  - **S4:** giá mở phiên kế tiếp. Bỏ lệnh nếu giá mở ở mức trần.
- **Lý do:** các lần thử dùng trigger ngắn hạn, ORB (#15) và đánh ngược cú sốc H2 (#12), đều có lãi gộp gần 0 nên phí ăn hết.

### Bước 06. Risk Management
**Khối lượng:**
- **Spot/ETF:** mỗi lần vào dùng 100% NAV.
- **Futures:** cổng được chấm ở **1×**, tức |notional| = NAV, đặt lại mỗi lần mở lệnh, đảo chiều hoặc roll.
  - Mô phỏng thêm **2×**, stress **3×**. Ở mỗi mức báo cáo NAV thấp nhất, drawdown và số lần bị thanh lý hoặc đóng cưỡng bức.
  - Nếu ở dev có lần bị thanh lý với 2× thì ghi "không dùng được ở 2×", kể cả khi 1× đạt.
  - Mức đòn bẩy thực tế khi giao dịch chờ người dùng chốt.

**Stop loss:**
- **S1, S3, F1, F2, F3:** không có SL theo giá. Lệnh chỉ đóng khi tín hiệu đổi ở lần xét tuần sau.
- **S2, F4:** SL chính là mức thoát kênh 20 phiên ở bước 03.
- **S4:** không có SL. Lệnh giữ cố định đến T+5.

**Ký quỹ:**
- **ETH perp:** isolated margin, tính theo mark M1, funding theo từng bản ghi `fundingTime`, ký quỹ duy trì theo bậc.
- **CME:** hạch toán theo settlement, ký quỹ qua đêm, làm tròn xuống số hợp đồng nguyên khi kiểm tra khả thi.

**Chi phí mỗi chiều** (giả định, **chưa xác minh**; người dùng chốt theo tài khoản thật trước khi chạy dev):

| | Phí | Trượt giá | Khác |
|---|---|---|---|
| S1 ETH spot | 0,10% | 0,02% | |
| S2 PAXG | 0,10% | 0,10% | Hạn mức theo thanh khoản M1, chốt trước dev |
| S3 SPY | 0% | 0,02% | |
| S4 E1VFVN30 | 0,15% | 0,10% | Thuế bán 0,10% |
| F1 ETH perp | 0,05% (taker) | 0,02% | Funding |
| F2/F3/F4 | 2,24 / 2,24 / 2,51 USD mỗi hợp đồng (mức tham chiếu IBKR do Codex dẫn) | 1 tick | |

### Bước 07. Trade Management
- **Không chốt lời từng phần, không có TP cố định.**
- **S2, F4:** mức thoát kênh 20 phiên tự di chuyển sau mỗi nến D1, nên đây chính là kiểu dời SL. Lần thử Donchian (#17) cho thấy chính cách thoát theo kiểu dời SL mới tạo ra lợi thế.
- **Futures (F2, F3, F4):** roll hợp đồng.
  - ES/NQ roll theo lịch CME.
  - GC roll 5 phiên trước mốc First Position hoặc First Notice, lấy mốc nào sớm hơn.
  - Roll không tính là một vòng giao dịch.
- **S4:** khóa theo lịch thanh toán T+2, không quản lý thêm.

### Bước 08. Exit Strategy
| | Thoát lệnh |
|---|---|
| S1, S3 | Lần xét tuần sau mà bias không còn dương thì bán, về tiền mặt |
| F1, F2, F3 | Tín hiệu đổi dấu thì đảo chiều; bằng 0 thì về tiền mặt |
| S2 | Giá đóng D1 dưới đáy 20 ngày trước thì bán |
| F4 | Long thoát khi đóng dưới đáy 20 phiên, short thoát khi đóng trên đỉnh 20 phiên; phá kênh 55 phiên theo hướng ngược thì đảo chiều |
| S4 | Bán tại giá mở phiên T+5 tính từ ngày mua; hoãn nếu giá ở sàn hoặc mã bị đình chỉ |

### Bước 09. Backtest & Journal
**Tách dữ liệu:** dev kết thúc trước 28/11/2024. **Holdout lịch sử chung là [28/11/2024, 28/11/2026).**
- Điều kiện đã kiểm tra: dự án chưa từng chấm các mã này. SPY chỉ được dùng dưới dạng danh sách ngày phiên (`data/spy_sessions.csv`, không có giá) để kiểm lịch cho ORB. ETH ở mục 17 chỉ được bàn, chưa chạy.
- Nếu dữ liệu holdout của mã nào đã ảnh hưởng đến việc chọn luật thì mã đó chuyển sang kỳ forward.

**Đối chứng:** mỗi kỳ bắt đầu bằng tiền mặt. Δ = lợi suất ngày ròng của luật trừ lợi suất ngày của đối chứng.
- **Spot/ETF:** mua và giữ, với tỷ trọng ban đầu bằng tỷ trọng NAV bình quân của luật ở dev. Khóa trước holdout.
- **Futures:** long cuốn kỳ hạn (ETH: long perp có funding), với tỷ trọng ban đầu bằng phơi nhiễm tuyệt đối bình quân ở dev, tối đa 100%. Khóa trước holdout. Câu hỏi được kiểm định: thêm nhánh short có tốt hơn chỉ giữ long không.
- Mua và giữ 100% chỉ dùng để tham chiếu.

| Cổng (cần đạt tất cả) | Dev | Holdout |
|---|---|---|
| Số vòng đã khớp (chỉ tính thoát hoặc đảo chiều theo tín hiệu) | ≥ 12 | ≥ 4 |
| NAV ròng | CAGR > 0, drawdown tối đa ≤ đối chứng | Như dev |
| Vượt đối chứng | Δ trung bình > 0 toàn kỳ và ở ≥ 3/4 đoạn bằng nhau | Δ trung bình > 0 và p một phía ≤ 0,00625 |
| Nhân đôi phí và trượt giá | Δ trung bình vẫn > 0 | Như dev |

- **Cách tính p:** stationary bootstrap trên Δ, khối trung bình 20 phiên.
- **Bonferroni chia cho 8,** kể cả mã dừng sớm hoặc không chạy được. Thảo luận 11 ban đầu chia cho 4 (p ≤ 0,0125); thảo luận 12 đổi thành 8.
- **Thiếu mẫu:** đếm số vòng trước khi xem P&L. Dưới sàn thì ghi **thiếu mẫu** và dừng, không nới ngưỡng. SPY (dự kiến 1–4 vòng/năm, chưa xác minh) có nguy cơ thiếu mẫu ở holdout; điều này được chấp nhận trước.
- **Trình tự:** mỗi mã chạy dev một lần. Qua dev và được duyệt riêng thì mở holdout một lần. Qua holdout thì chỉ chuyển sang chạy giấy. R và Calmar không dùng làm cổng.
- **Báo cáo (không dùng để chấm):** P&L và số vòng tách theo long/short; kết quả ở 1×/2×/3×; kết quả theo từng năm.

**Hạn chế ghi trước:**
- **ETH:** trùng thời gian với nghiên cứu BTC. Chưa luật nào được chấm trên giá ETH, nhưng kinh nghiệm từ BTC có thể đã ảnh hưởng đến cách chọn luật.
- **ES và NQ:** có thể cho kết quả rất giống nhau, nên hai kết quả đạt không phải hai bằng chứng độc lập. Mức tương quan **chưa xác minh**.
- **S3 và F2:** dùng cùng ngưỡng SMA100.

**Nhật ký:** mỗi tín hiệu (backtest, chạy giấy và tin nhắn bot) ghi đủ 9 mục theo khung này:
1. Regime: ghi "không dùng".
2. Bias và giá trị của nó.
3. Mức POI, nếu có.
4. Thời điểm setup.
5. Giá vào.
6. Khối lượng, đòn bẩy và mức SL hoặc mức thoát.
7. Cách quản lý lệnh.
8. Điều kiện thoát.
9. Kết quả sau khi đóng lệnh.

**Dữ liệu:**
- **Crypto (S1, S2, F1):** Binance REST. `data.py` đã có klines spot/perp và funding; cần thêm khung `1d` và mark M1. PAXG spot niêm yết 08/2020, theo thông báo Binance do Codex dẫn.
- **SPY:** Tiingo EOD. Dùng giá gốc để khớp, giá điều chỉnh để tính tín hiệu, cổ tức và chia tách tính vào NAV.
- **E1VFVN30:** CSV xuất từ CafeF theo năm, lưu bản gốc và SHA-256; áp lô, trần/sàn và lịch thanh toán. Độ phủ **chưa xác minh**.
- **ES/NQ/GC:** dữ liệu theo từng kỳ hạn qua Databento (có phí, có tín dụng thử) hoặc CSV. Nguồn miễn phí đủ độ phủ **chưa xác minh**. Tín hiệu tính trên chuỗi nối theo tỷ lệ; khớp lệnh và P&L tính trên giá gốc của hợp đồng đang giữ. SPY/QQQ/GLD chỉ để thăm dò, không dùng để chấm.

**Hai giai đoạn:**
- **A, chạy được ngay:** S1, S2, F1. Chỉ cần dữ liệu Binance.
- **B:** S3, S4, F2, F3, F4. Chỉ bắt đầu khi người dùng tự tạo API key Tiingo và Databento, và tự xuất CSV từ CafeF. Bot không tạo tài khoản thay người dùng.

**Code (diff tối thiểu):**
- Thêm khung `1d` và mark M1 vào `data.py`.
- Viết một vòng NAV D1 đọc CSV, dựa trên `voltarget.py`, có phần roll và thanh lý.
- Thêm bộ đọc CSV theo kỳ hạn.
- Thêm một test tổng hợp kiểm tra khớp ở phiên sau, khóa thanh toán, roll và funding.
- Mô phỏng M1 trong `core.py` giữ nguyên.

**Đã thay đổi so với đề xuất ban đầu:**
- **Holdout:** Codex (thảo luận 11) đề xuất holdout forward 24 tháng. Claude đề nghị dùng holdout lịch sử vì chưa chấm các mã này; Codex đồng ý.
- **Claude thêm:** đăng ký trước việc SPY có thể thiếu mẫu; chia hai giai đoạn theo nguồn dữ liệu; báo cáo P&L tách theo chiều.
- **Codex thêm:** đối chứng theo tỷ trọng bình quân; bỏ R và Calmar khỏi cổng; chấm ở 1× và stress 2×/3×.
- **NQ:** Claude đề xuất bỏ NQ vì trùng với ES. NQ được giữ lại vì người dùng đã chọn ES/NQ/GC.

**Hoãn:**
- XAUUSDT perp: ra mắt 01/2026, sau mốc dev.
- Bán khống với spot/ETF.
- SL/TP trong phiên.
- Lọc regime và POI cho các luật chưa có hai bước này.
- Tự động tải CafeF.
- SOL và rổ altcoin (survivorship bias).
- Cổ phiếu riêng lẻ Mỹ/Việt Nam: cần danh mục theo thời điểm và danh sách mã bị hủy niêm yết.

**Người dùng cần quyết định trước khi đăng ký chính thức:**
- (a) Duyệt 8 luật và bảng cổng ở trên.
- (b) Chốt mức phí thật cho từng thị trường.
- (c) Có làm giai đoạn B không. Nếu có, bạn tự tạo API key Tiingo và Databento, và tự xuất CSV từ CafeF.
- (d) Mức đòn bẩy định dùng khi giao dịch. Cổng chỉ chấm ở 1×; 2× và 3× chỉ để báo cáo.

### 19c. Phê duyệt và chi tiết cài đặt giai đoạn A (28/11/2026, ghi TRƯỚC khi chạy, chưa xem kết quả)
**Người dùng duyệt:** "hãy làm việc đã lên trong plan", và trả lời ba câu hỏi:
- (a) Duyệt 8 luật và bảng cổng ở mục 19.
- (b) Dùng mức phí giả định ở bước 06.
- (c) Chỉ làm giai đoạn A (S1 ETH spot, S2 PAXG spot, F1 ETH perp). Giai đoạn B chờ key và file.
- (d) Đòn bẩy người dùng định dùng là **10×**. Cổng vẫn chấm ở 1×; báo cáo thêm 2×, 3× và **10×**.

**Chi tiết cài đặt, chốt trước khi chạy:**
- **Dev:** S1 và F1 từ 01/01/2020, S2 từ 01/01/2021, đến hết 27/11/2024 (nến D1 cuối mở ngày 27/11/2024). Không tải dữ liệu nào từ 28/11/2024 trở đi.
- **Tín hiệu:** tính trên giá đóng D1 (UTC) của Binance.
  - S1: lợi suất 28 ngày của ETHBTC spot, tức close(Chủ nhật) / close(Chủ nhật − 28 ngày) − 1.
  - F1: tương tự, trên giá đóng D1 của ETHUSDT perp.
  - S2: đỉnh và đáy là high và low của 55 (hoặc 20) nến D1 liền trước, không tính nến tín hiệu.
- **Khớp lệnh:** giá mở của nến M1 lúc 00:01 UTC ngày sau tín hiệu, tải riêng từng phút cần dùng. Mua chịu +trượt giá, bán chịu −trượt giá, phí tính trên giá trị lệnh.
- **Funding (F1 và đối chứng F1):** −vị thế (số coin có dấu) × markPrice × rate ở mỗi `fundingTime`. Bản ghi cũ thiếu markPrice thì dùng giá đóng D1 của ngày đó.
- **Đòn bẩy và thanh lý (F1):**
  - Notional = L × NAV, đặt lại ở mỗi lần mở lệnh hoặc đảo chiều. Số coin giữ nguyên giữa hai lần đó.
  - Thanh lý (isolated, toàn bộ NAV làm ký quỹ) khi high/low D1 của **mark price** chạm giá vào × (1 ∓ (1/L − 0,5%)). Tỷ lệ ký quỹ duy trì 0,5% là giả định, **chưa xác minh**.
  - Bị thanh lý thì NAV về 0 và luật dừng ở mức đòn bẩy đó.
  - Dùng D1 thay cho mark M1 để đỡ phải tải hàng triệu nến. High/low của D1 bao trọn mọi giá M1 trong ngày, nên cách này không bỏ sót lần thanh lý nào.
- **Hạn mức thanh khoản PAXG:** không áp dụng, vì kết quả tính theo %, không phụ thuộc quy mô vốn. Báo cáo khối lượng giao dịch của phút khớp lệnh để người dùng tự đánh giá.
- **Đối chứng:**
  - Tỷ trọng w = phơi nhiễm bình quân theo ngày của luật ở dev: tỷ lệ NAV nằm trong tài sản với spot, |notional|/NAV với F1, tối đa 1.
  - Đối chứng mua (F1: long perp) với tỷ trọng w tại M1 00:01 của ngày dev đầu tiên, cùng chi phí và funding, phần còn lại là tiền mặt lãi 0%.
- **Bốn đoạn:** chia dev thành 4 khoảng bằng nhau theo số ngày.
- **Δ** = lợi suất NAV ngày của luật − lợi suất NAV ngày của đối chứng, định giá theo giá đóng D1.
- **Thứ tự chạy:** đếm số vòng trước. Dưới 12 vòng thì in **thiếu mẫu** và không tính P&L.
- Ở dev không tính p. Bootstrap chỉ dùng ở holdout.

**Sửa sau review của Codex (trước khi chạy, chưa xem kết quả):**
- **Cắt dữ liệu holdout:** mọi request (D1, mark, funding, M1) có thêm `endTime` trước 28/11/2024. Nếu không có nến M1 nào trong vòng 1 ngày sau 00:01 thì dừng.
- **Định cỡ perp:** notional đúng bằng L × NAV, phí trừ vào ký quỹ. Spot vẫn mua bằng 100% NAV sau phí.
- **Funding thiếu markPrice:** dùng giá đóng D1 gần nhất đã biết, tức của ngày trước.
- **Ngày vào lệnh của F1:** thanh lý vẫn xét trên cả nến D1, kể cả phút 00:00–00:01 trước lúc khớp, nên hơi bảo thủ.
- **Drawdown:** tính từ vốn ban đầu 1,0.
- **Nhật ký:** mỗi lệnh ghi đủ 9 bước vào `reports/multimarket_<rule>_trades.csv`.

### 19d. Kết quả dev giai đoạn A (28/11/2026, chạy đúng một lần; chi tiết ở `reports/multimarket_dev.md`)
Không tải dữ liệu nào từ 28/11/2024 trở đi. **Holdout vẫn đóng.**

| Luật | Số vòng | CAGR luật / đối chứng | Max DD luật / đối chứng | Δ trung bình/ngày | Kết luận |
|---|---|---|---|---|---|
| S1 ETH spot (ETHBTC 28 ngày) | 33 | 19,7% / 69,8% (w = 0,457) | 62,2% / 76,8% | −10,8 bp, dương 1/4 đoạn | **Trượt 3 cổng** |
| S2 PAXG (Donchian 55/20) | 9 | — | — | — | **Thiếu mẫu** (< 12), dừng trước khi tính P&L |
| F1 ETH perp long/short (28 ngày) | 51 | 89,2% / 76,1% (w = 0,960) | 69,7% / 99,5% | −64,6 bp, dương 1/4 đoạn | **Trượt 3 cổng** |

**S1:**
- Luật chỉ giữ ETH khoảng 46% thời gian. Phần lớn thời gian ngoài thị trường rơi vào lúc ETH tăng mạnh: năm 2021 luật lãi +69% trong khi đối chứng +330%.
- Luật chỉ thắng rõ trong năm 2022: +2,2% so với −64,8% của đối chứng.

**F1:**
- **Nhánh short gần như không đóng góp gì:** 26 lệnh short, win 34,6%, tổng +0,25. So với 25 lệnh long, tổng +4,66. Điều này khớp với chẩn đoán từ BTC (J/K/L).
- **Đối chứng đã đăng ký bị biến dạng:**
  - Long perp giữ cố định số coin từ 2020 phải trả funding trên notional ngày càng lớn, nên ký quỹ bị bào mòn.
  - Kết quả là đến 2022 đối chứng thành đòn bẩy cao: drawdown 99,5%, rồi +398% trong năm 2023.
  - Mình không tìm thấy lỗi code; đây là hệ quả của cách đối chứng đã đăng ký. Cổng vẫn chấm theo đúng đăng ký.
- **Chẩn đoán thêm, không dùng để chấm, chạy sau khi đã thấy kết quả:**
  - So với đối chứng kiểu spot (giữ 0,96 ETH, không funding), F1 vẫn có Δ trung bình −1,6 bp/ngày, dương 1/4 đoạn.
  - Kết luận "trượt" không phụ thuộc vào việc đối chứng bị biến dạng.
- **Đòn bẩy (chỉ báo cáo; thanh lý tính với mark D1 và ký quỹ duy trì 0,5% giả định):**

  | Đòn bẩy | Kết quả |
  |---|---|
  | 1× | Không bị thanh lý, NAV thấp nhất 0,894 |
  | 2× | Không bị thanh lý, max DD 91% |
  | 3× | **Bị thanh lý ngày 26/05/2021** |
  | **10×** (mức người dùng định dùng) | **Bị thanh lý ngày 08/07/2020**, tức tháng thứ 7 của dev |

**Kết luận:**
- Theo quy tắc dừng đã đăng ký, cả ba luật giai đoạn A **dừng**, holdout không mở.
- Bốn luật Bonferroni còn lại thuộc giai đoạn B (SPY, E1VFVN30, ES, NQ, GC) vẫn chờ dữ liệu.

## 20. Lần thử #22: BTC hằng ngày theo động lượng 7 ngày, ít nhất 1 lệnh/ngày (thảo luận 13, đăng ký trước, chờ người dùng duyệt)
Codex 3/3 lượt, **Gemini bị bỏ qua** (hết quota trong ngày), Claude 3/3. Toàn văn ở `discussion_log_13_daily.md`.

**Lý do mở lại:** người dùng muốn ít nhất 1 lệnh mỗi ngày (28/11/2026) và đã chọn mở vòng mới, dù mục 17 đã dừng tìm kiếm trên BTC. Đây là lần thử thứ 22, nên dev chỉ dùng để sàng lọc. **Cả hai bên dự báo khả năng cao là trượt.**

**Luật duy nhất (theo khung 9 bước):**
- **01 Regime:** không dùng.
- **02 Bias:** lợi suất giữa giá đóng D1 (UTC) vừa hoàn tất và giá đóng D1 7 ngày trước. ≥ 0 thì LONG, < 0 thì SHORT. Mỗi ngày đều có một chiều, không có ngày đứng ngoài.
- **03 POI:** không dùng.
- **04 Setup:** mỗi ngày lúc 00:00 UTC.
- **05 Entry:** market BTCUSDT perp tại giá mở M1 lúc 00:01 UTC.
- **06 Risk:** SL cách giá khớp 1 × ATR(14) D1, tính trên các nến D1 đã đóng. 1R = 0,25% vốn đầu kỳ, chỉ dùng để quy ra R.
- **07 Trade Management:** không TP, không trailing. Mỗi lúc một vị thế.
- **08 Exit:** chạm SL (SL-first, xử lý gap như `core.outcomes`), hoặc thoát cuối ngày theo giá đóng M1 23:58 UTC.
- **09:** xem cổng bên dưới.

**Cơ sở:** nghiên cứu ghi nhận động lượng của BTC ở chân trời tuần (Liu & Tsyvinski, do Codex dẫn). Việc nó có dự báo được cho ngày kế tiếp hay không **chưa xác minh**.

**Chi phí:** taker 0,05% + trượt giá 0,02% mỗi chiều (≈ 14 bp khứ hồi); funding theo lịch sử. Stress: nhân đôi phí và trượt giá, giữ funding.
- Với SL khoảng 3%, chi phí ≈ 0,047R/lệnh. Để đạt +0,10R thì cần lãi khoảng **44 bp từ giá mỗi lệnh**.
- 365 vòng/năm tốn khoảng 51% notional mỗi năm, trước funding. Đây là ước tính, **chưa xác minh**.

**Dev [28/05/2020, 28/11/2025), 5 cửa sổ cũ.** Trước khi chấm, kiểm tra dữ liệu H1, M1 và funding. Ngày thiếu dữ liệu được ghi rõ; nếu chúng làm trượt cổng tần suất thì kết luận "trượt do dữ liệu", không sửa.

| Cổng (cần đạt tất cả) | Dev | Holdout [28/11/2025, 28/11/2026) |
|---|---|---|
| Tần suất (theo ngày UTC của lệnh mở) | Trung bình ≥ 1 lệnh/ngày và 100% số ngày có lệnh | Như dev |
| Kỳ vọng ròng | ≥ +0,10R/lệnh | ≥ +0,10R và cận dưới một phía 95% > 0 |
| Nhân đôi chi phí | Kỳ vọng > 0 | Như dev |
| Ổn định | Lãi ≥ 4/5 cửa sổ | Lãi ≥ 3/4 quý |
| So với đối chứng (luôn LONG, cùng lịch, SL, chi phí) | Kỳ vọng cao hơn | Cận dưới một phía 95% của chênh lệch > 0 |
| Drawdown theo chuỗi lệnh đóng | ≤ 40R | ≤ 40R |

- Bootstrap: stationary bootstrap, ghép cặp theo ngày, khối trung bình 14 ngày.
- Báo cáo thêm (không dùng để chấm): kết quả tách LONG/SHORT, chi phí theo R, drawdown ở mức chi phí gấp đôi.

**Holdout:**
- Chỉ mở khi dev đạt, và chỉ chạy một lần.
- M1 và funding của kỳ holdout chỉ được tải sau khi dev đạt.
- H1 của kỳ này đã có trên đĩa vì bot dùng để gửi tín hiệu luật L/C. Tuy vậy chưa có lời/lỗ nào của luật này được tính trên kỳ đó.

**Dừng:**
- Trượt bất kỳ cổng nào thì dừng luật, không chỉnh rồi chạy lại.
- Qua hết thì chuyển sang chạy giấy.
- Nếu trượt: bot báo một lần "Luật BTC hằng ngày chưa qua cổng [tên cổng]", rồi tiếp tục luồng tín hiệu luật C với nhãn "chưa qua kiểm định" cho tới khi người dùng quyết định.

**Code tối thiểu:**
- Dựng nến D1 bằng `resample_full`.
- Thêm tùy chọn `tp_r=None` vào `core.outcomes`; luật cũ giữ mặc định 2R. Gọi với `bar` = 24 giờ, `sl_atr` = 1, `hold_min` = 1438.
- Dịch biên của `core.run` theo ngày vào lệnh.
- Một test tổng hợp kiểm tra đúng một lệnh mỗi ngày, kể cả hai ngày biên.

**Hoãn:** biến thể GIỮ vị thế. Biến thể này chỉ đổi chiều khi tín hiệu đổi và dời SL mỗi ngày, nên tốn ít phí hơn; nhưng những ngày báo "giữ" không có lệnh mở mới, nên không đúng nghĩa đen "1 lệnh/ngày". Nếu người dùng muốn thì đăng ký riêng.

**Đã thay đổi trong thảo luận:**
- Claude đề xuất thêm biến thể GIỮ. Codex giữ một biến thể, vì GIỮ không đếm được là lệnh mở mới; Claude đồng ý.
- Codex sửa lại phép tính chi phí của Claude.
- Ngưỡng drawdown đổi từ 25R thành 40R.

**Người dùng duyệt (28/11/2026):** "Duyệt, chạy dev". Chi tiết cài đặt chốt trước khi chạy, chưa xem kết quả:
- **Tín hiệu:** dùng nến D1 dựng từ H1 perp (`resample_full`, chỉ lấy ngày đủ 24 nến). Giá đóng 7 ngày trước lấy theo đúng ngày lịch; ngày nào thiếu thì không có tín hiệu, và cổng tần suất sẽ bắt được.
- **Biên dev:** nến tín hiệu từ 27/05/2020 đến 26/11/2025, nên lệnh vào từ 28/05/2020 đến 27/11/2025, và lệnh cuối thoát 23:59 ngày 27/11/2025.
- **Mô phỏng:** dùng `core.outcomes` với `tp_r=None` (thêm tham số; mặc định vẫn 2R), `bar` = 24 giờ, `sl_atr` = 1, `hold_min` = 1438 (từ 00:01 đến hết phút 23:58).
- **Chọn lệnh:** `core.run` giữ nguyên, kể cả chặn −4R/ngày. Với 1 lệnh/ngày và SL 1R, chặn này chỉ kích hoạt khi có gap từ 4R trở lên; nếu xảy ra thì cổng tần suất sẽ ghi nhận.
- **Funding:** dùng markPrice lịch sử; bản ghi thiếu thì lấy giá đóng M1 của phút đã đóng gần nhất, như `h4d1_dev.py`.
- **Cửa sổ:** 5 cửa sổ cũ, xếp theo thời điểm thoát lệnh.
- **Đối chứng:** luôn LONG, chạy cùng hàm.
- **Sửa sau review của Codex (trước khi chạy):**
  - Chặn −4R/ngày và `free` của `core.run` không thể bỏ ngày nào, vì lệnh trước luôn thoát từ hôm trước.
  - Thêm bước dừng trước khi chấm nếu M1 có phút trùng hoặc lệch thứ tự, hoặc funding còn giá trị không hữu hạn sau fallback; khi đó ghi "trượt do dữ liệu".
  - Liệt kê đủ mọi ngày không có lệnh.

**Kết quả dev, lần thử #22** (28/11/2026, chạy đúng một lần; chi tiết ở `reports/daily_dev.md`, danh sách lệnh ở `reports/daily_dev_trades.csv`):
- **Dữ liệu:** đủ 2.894.400/2.894.400 phút M1 của dev, không thiếu, không trùng, không lỗi. Đủ 2.010/2.010 ngày có lệnh.
- **Kết quả:**

  | | Luật | Đối chứng luôn LONG |
  |---|---|---|
  | Số lệnh | 2.010 | 2.010 |
  | Win | 43,9% | — |
  | Kỳ vọng | **−0,020R** | −0,007R |
  | Kỳ vọng khi nhân đôi chi phí | −0,055R | −0,042R |
  | PF | 0,92 | — |
  | Max DD | 58,1R | 41,5R |
  | Tổng | −39,3R | −13,4R |

- **Theo cửa sổ:** R của 5 cửa sổ lần lượt +3,1 / −7,4 / −6,4 / −10,6 / −17,9, tức chỉ lãi 1/5 cửa sổ.
- **Đạt 2/7 cổng** (cả hai cổng tần suất). **Trượt 5 cổng:** kỳ vọng, nhân đôi chi phí, cửa sổ, đối chứng, drawdown. **Dừng luật, holdout vẫn đóng.**
- **Chẩn đoán (không dùng để chấm):**
  - LONG: +0,005R trên 1.077 lệnh. SHORT: −0,048R trên 933 lệnh. Nhánh short tiếp tục là phần kéo xuống.
  - Chi phí trung vị chỉ 0,033R, thấp hơn ước tính 0,047R. Vì vậy chi phí không phải nguyên nhân chính: động lượng 7 ngày gần như không dự báo được chiều của ngày kế tiếp.
  - 89% lệnh thoát cuối ngày, kỳ vọng nhóm này +0,103R; phần lỗ đến từ các lệnh chạm SL.
- **Bot:** theo đăng ký, bot tiếp tục gửi luật C (nhãn "chưa qua kiểm định") cho đến khi người dùng quyết định.

## 21. Chương trình mới: BTC, vàng, S&P 500, Nasdaq 100 (thảo luận 14, đăng ký trước, chờ người dùng duyệt)
Codex 3/3 lượt, **Gemini bị bỏ qua** (hết quota trong ngày), Claude 3/3. Toàn văn ở `discussion_log_14_four_markets.md`.

**Yêu cầu của người dùng (28/11/2026):**
1. Chỉ giao dịch BTC, vàng, S&P 500, Nasdaq 100.
2. Ít nhất 1 lệnh mỗi ngày cho mỗi mã.
3. Mỗi 2 giờ gửi tín hiệu; tin nhắn chỉ gồm mã, chiều, Entry, TP, SL.
4. Bỏ các rule cũ không cần thiết.

Mục tiêu: **giữ vốn** và **R:R cao nhất có thể**.

**Người dùng chọn:**
- Dữ liệu vàng và chỉ số qua key Tiingo hoặc Databento, do người dùng tự tạo.
- Kiểm định trước; chỉ gửi tín hiệu của mã đã qua.
- Tin nhắn chỉ có Entry/TP/SL.
- Xóa bot và script nghiên cứu cũ, không commit trước khi xóa.

**Dọn dẹp đã làm (28/11/2026):**
- Xóa các script của lần thử 1–22: `phase0`, `phase1`, `round2_dev`, `h4d1_dev`, `shock_dev`, `carry`, `orb`, `voltarget`, `pdfade`, `donchian`, `multimarket`, `daily`.
  - `daily.py` (lần thử #22) chưa từng được commit nên đã mất hẳn; kết quả vẫn còn ở `reports/daily_dev.md`.
  - Các script khác vẫn còn trong lịch sử git.
- Gọn `bot.py`, chỉ còn `message()` (mã, chiều, Entry, TP, SL) và `send()`.
- Tắt task `bottrade-telegram-H1` (luật C); task không bị xóa.
- **Dừng chạy giấy Donchian ở mục 16** vì code của nó đã bị xóa theo lựa chọn của người dùng.
- Giữ lại `core.py`, `data.py`, `reports/` và PLAN.md.

**Luật chung (một họ, ít tham số):**
- **Nến quan sát:** nến H2 cố định mỗi ngày. BTC dùng 00:00–02:00 UTC, mỗi ngày kể cả cuối tuần. Vàng và hai chỉ số dùng 14:00–16:00 UTC theo lịch CME.
- **Chiều:** giá đóng ≥ giá mở thì LONG, còn lại SHORT.
- **Vào lệnh:** lệnh market 1 phút sau khi nến đóng.
- **SL:** cách Entry 1 × ATR(14) H2, làm tròn lên theo tick.
- **TP:** cách Entry 2R, tức **R:R 2:1 trước phí**; hòa vốn cần win khoảng 33,3%.
- **Thoát:** chạm TP hoặc SL, hoặc đầu phút cuối của phiên/ngày.
- **Cơ sở:** nghiên cứu về động lượng trong phiên ở futures và BTC, do Codex dẫn. Đây là bằng chứng gián tiếp: các nghiên cứu nói về nửa giờ đầu và nửa giờ cuối phiên, không phải nến 2 giờ với TP 2R. Lợi thế của luật **chưa xác minh**.
- **Gần với lần thử đã trượt:** ORB #15 có lãi gộp 0,00R. Giờ quan sát được khóa trước khi chấm.

**Mã và nguồn dữ liệu (khóa trước khi xem P&L):**

| Mã | Nguồn chính | Nếu chỉ có Tiingo |
|---|---|---|
| BTC | BTCUSDT perp, Binance M1 + funding (đã có trên đĩa); phí 0,05% + trượt 0,02% mỗi chiều | — |
| Vàng | MGC, Databento M1 | GLD |
| S&P 500 | MES, Databento M1 | SPY |
| Nasdaq 100 | MNQ, Databento M1 | QQQ |

- **CME:** chọn kỳ hạn theo khối lượng phiên trước, roll trước ngày giao nhận/đáo hạn.
- **ETF:** chỉ dùng phần của khung 14:00–16:00 UTC nằm trong phiên chính; ATR tính trên nến 120 phút hoàn chỉnh từ lúc mở phiên.
- **Lịch:** tính cả phiên rút ngắn, bỏ ngày sàn đóng cửa.
- Độ phủ M1, phí thực tế và khả năng vay để SHORT ETF **chưa xác minh**.

**Giữ vốn (áp khi chạy thật và trong mô phỏng danh mục):**
- Rủi ro tới SL (tính cả phí) ≤ 0,20% NAV mỗi lệnh; cụm hai chỉ số ≤ 0,30%; tổng danh mục ≤ 0,70%.
- Notional gộp ≤ 1× NAV, tức không đòn bẩy. Nếu 1 lot đã vượt trần thì bỏ lệnh.
- Khóa lệnh mới khi NAV giảm 0,60% trong ngày hoặc 2% trong tuần (UTC). **Khi chạy thật, khóa giữ vốn được ưu tiên, nên có thể không đủ 1 lệnh/ngày.**

**Cổng từng mã** (chạy riêng từng mã, trước giới hạn danh mục; cần đạt tất cả):
- Có lệnh khớp ở 100% ngày mở cửa.
- Kỳ vọng ròng ≥ +0,10R; vẫn dương khi chạy lại khớp lệnh với phí và trượt gấp đôi.
- Vượt đối chứng luôn LONG (cùng lịch, cùng bracket).
- Lãi ≥ 4/5 cửa sổ ở dev và ≥ 3/4 quý ở holdout.
- DD ≤ 25R.
- Chuỗi lỗ dài nhất và phân vị 95% bootstrap chỉ báo cáo, không dùng để chấm.

**Cổng danh mục:** áp mọi giới hạn giữ vốn theo đúng thứ tự thời gian. DD ≤ 5% NAV ở cả mức chi phí 1× và 2×. Báo số ngày và số lệnh bị khóa của từng mã.

**Dev, holdout, thống kê:**
- **Dev:** BTC và CME dùng [28/05/2020, 28/11/2025). ETF cần ít nhất 5 năm M1.
- **Holdout:** [28/11/2025, 28/11/2026), mỗi mã mở đúng một lần sau khi qua dev.
- **Thống kê:** stationary bootstrap ghép cặp, khối trung bình 14 ngày, cho cả kỳ vọng > 0 và chênh lệch với đối chứng LONG. Lấy p lớn hơn trong hai cho mỗi mã. Holm 5% trên 4 mã; mã chưa chấm tính p = 1.

**Thứ tự:** BTC trước, vì dữ liệu đã có. Ba mã còn lại chạy khi người dùng có key. Trượt thì dừng mã đó.

**Hoãn:** TP 3R. Chỉ xét sau khi 2R đạt, bằng một kỳ kiểm định mới.

**Bot:** xét mỗi 2 giờ. Chỉ gửi lệnh mới của mã đã qua kiểm định, đúng định dạng `Mã, Side, Entry, TP, SL`. Mốc không có lệnh thì im lặng. Vì mỗi mã có 1 lệnh/ngày, **phần lớn các mốc 2 giờ sẽ không có tin.**

**Code tối thiểu:**
- Thêm bộ đọc M1 và lịch vào `data.py`.
- Dùng lại `core.outcomes` và `core.run`; thêm hạn thoát theo phiên, phí theo hợp đồng và vòng NAV chung.
- Test: phiên rút ngắn, gap qua SL, khóa vốn.

**Đã thay đổi trong thảo luận:**
- Claude: đổi cổng chuỗi lỗ thành chỉ báo cáo (Codex tính xác suất có chuỗi ≥ 16 lệnh lỗ khoảng 39%).
- Claude: tách cổng tần suất từng mã ra khỏi giới hạn danh mục, vì khóa ngày/tuần sẽ tự làm trượt cổng 100% ngày.
- Codex: thêm phương án ETF và chạy lại khớp lệnh ở mức chi phí 2×.

**Người dùng duyệt (28/11/2026):** "Duyệt, chạy BTC". Chi tiết cài đặt cho BTC, chốt trước khi chạy, chưa xem kết quả:
- **Nến:** H2 dựng từ H1 perp, mốc bắt đầu từ epoch, nên các nến H2 bắt đầu ở giờ chẵn UTC. Nến tín hiệu là nến 00:00–02:00 UTC mỗi ngày. ATR(14) tính trên chuỗi H2 liên tục và lấy giá trị tại nến tín hiệu.
- **Lệnh:** vào ở giá mở M1 lúc 02:01 UTC. SL = 1 × ATR, TP = 2R, cả hai tính từ giá khớp (đã có trượt giá).
- **Thoát theo giờ:** lấy giá đóng của nến M1 23:58, tức xấp xỉ giá mở phút 23:59. Thời gian giữ là 1.318 phút (02:01 → 23:58).
- **Chạy bằng** `core.outcomes(bar=2h, sl_atr=1, tp_r=2, hold_min=1318)` và `core.run`.
- **Làm tròn SL theo tick:** không áp dụng. Tick của BTCUSDT là 0,1 USD, chưa tới 0,01% của R.
- **Nhân đôi chi phí:** chạy lại `outcomes` với phí và trượt gấp đôi; dùng R của lần chạy lại này.
- **Dev:** lệnh vào từ 28/05/2020 đến 27/11/2025, gồm mọi ngày lịch. Năm cửa sổ cũ, xếp theo thời điểm thoát lệnh.
- **Danh mục, khi mới có BTC (chỉ báo cáo tạm):** NAV cộng dồn theo R × 0,20% / (1 + chi phí của lệnh tính theo R), với khóa ngày −0,60% và khóa tuần −2%. Cổng danh mục chỉ chấm khi đủ các mã.
- **Báo cáo thêm:** chuỗi lỗ dài nhất; phân vị 95% của chuỗi lỗ dài nhất qua 1.000 lần bootstrap khối, mỗi khối 14 lệnh.
- **Review của Codex trước khi chạy:** không có lỗi chặn. Đã thêm bước dừng nếu M1 có OHLC lỗi hoặc không có lệnh nào.
- **Hai điểm không sửa, ghi lại cho đầy đủ:**
  - Khóa ngày/tuần của danh mục cộng dồn tỷ suất từng lệnh thay vì so với NAV đầu ngày/tuần. Sai khác rất nhỏ, và phần này chỉ để báo cáo.
  - Funding tính trên khoảng (entry, exit] như mọi lần thử trước.

**Kết quả dev BTC, lần thử #23** (28/11/2026, chạy đúng một lần; chi tiết ở `reports/h2rule_btc_dev.md`, danh sách lệnh ở `reports/h2rule_btc_trades.csv`):
- **Dữ liệu:** M1 đủ 2.894.400/2.894.400 phút, không lỗi. Đủ 2.010/2.010 ngày có lệnh.
- **Kết quả:**

  | | Luật H2 | Đối chứng luôn LONG |
  |---|---|---|
  | Số lệnh | 2.010 | 2.010 |
  | Win (riêng chạm TP) | 34,7% (24,7%) | — |
  | Kỳ vọng | **−0,147R** | −0,117R |
  | Kỳ vọng khi khớp lại với chi phí gấp đôi | −0,290R | — |
  | PF | 0,78 | — |
  | Max DD | 305R | 238R |
  | Tổng | −296R | −235R |

- **Theo cửa sổ:** cả 5 cửa sổ đều lỗ.
- **Cổng:** đạt 1/6 (tần suất). **Trượt 5 cổng.** **Dừng BTC, holdout vẫn đóng.**
- **Chẩn đoán (không dùng để chấm):**
  - LONG −0,138R, SHORT −0,157R: cả hai chiều đều lỗ, tức chiều của nến 00:00–02:00 không dự báo được phần còn lại của ngày.
  - Chi phí trung vị 0,125R/lệnh, vì SL 1 ATR H2 hẹp. Riêng chi phí đã gần ngang mức kỳ vọng cần có.
  - Lệnh thoát theo giờ có kỳ vọng +0,213R, nhưng chỉ chiếm 18%. Phần lớn lệnh chạm SL trước TP.
  - Chuỗi lỗ dài nhất 13 lệnh; phân vị 95% từ bootstrap là 19.
- **Danh mục chỉ có BTC** (0,20% rủi ro mỗi lệnh): NAV còn 0,594, tức **mất 41% vốn**; max DD 41,4%. Các khóa ngày/tuần không chặn lệnh nào, vì mỗi ngày chỉ có 1 lệnh tối đa −0,20%.
- **Ý nghĩa cho 3 mã còn lại:** cùng một họ luật đã thất bại rõ trên BTC, nên khả năng vàng/S&P/Nasdaq đạt là thấp (suy luận, chưa kiểm). Holm vẫn tính trên 4 mã; BTC tính p = 1.

## 22. Lần thử #24: H1 theo xu hướng H4 + D1, khung 07:00–23:00 giờ VN (thảo luận 15, đăng ký trước, chờ người dùng duyệt)
Codex 3/3 lượt, **Gemini bị bỏ qua** (hết quota trong ngày), Claude 3/3. Toàn văn ở `discussion_log_15_h1_trend.md`.

**Yêu cầu của người dùng (28/11/2026):**
- Ít nhất 1 tín hiệu mỗi ngày.
- Chỉ nhận tín hiệu trong 07:00–23:00.
- Vào lệnh trên biểu đồ H1, nhưng phải theo xu hướng lớn của H4 và D1.

**Người dùng đã chọn:**
- Khung giờ tính theo **giờ Việt Nam (UTC+7)**.
- **Giữ điều kiện H4 + D1 chặt**, chấp nhận rằng chỉ khoảng 53% số ngày có thể có tín hiệu.

**Đếm trước khi chấm (chỉ dùng giá, không tính lời/lỗ):**
- Trong dev, H4 và D1 đồng thuận ở ít nhất một nến H1 đóng trong 00:00–15:00 UTC ở **1.053/2.010 ngày (52,4%)**. Codex đếm, Claude kiểm lại bằng Python và ra cùng con số.
- Theo từng năm: 49–60%.
- Hai phương án nới, chỉ để tham khảo: H4 chỉ cần giá đóng cùng phía EMA34 → 70,2%; H4 chỉ cần không ngược D1 → 93,5%.

**Luật (BTCUSDT perp; ba mã còn lại chờ key), theo khung 9 bước:**
- **01 Regime:** không dùng.
- **02 Bias:**
  - D1 chốt lúc 00:00 UTC: Close > EMA200 (`ema_sma`) là LONG, Close < EMA200 là SHORT.
  - H4 lấy nến vừa đóng gần nhất (`core.trend_h4`): Close > EMA34 > EMA89 > EMA200 là LONG, đảo dấu là SHORT.
  - Chỉ giao dịch khi H4 và D1 cùng chiều. Bỏ qua nếu bằng nhau, thiếu nến, hoặc chưa đủ nến để tính EMA.
- **03 POI:** không dùng.
- **04 Setup:** chỉ xét **khối H4 đồng thuận đầu tiên** của ngày. Chỉ xét các nến H1 đóng trong 00:00–15:00 UTC, tức 07:00–22:00 giờ VN.
- **05 Entry:**
  - Tín hiệu chính: H1 cắt EMA34 theo hướng đồng thuận, giống `core.base`. Nến trước có Close ≤ EMA34 và nến hiện tại có Close > EMA34 thì LONG; SHORT ngược lại.
  - **Mốc dự phòng:** nếu hết khối H4 đồng thuận đầu tiên mà chưa có cú cắt, vào theo hướng đồng thuận ở nến H1 đóng cuối khối (03:00, 07:00, 11:00 hoặc 15:00 UTC).
  - Khớp tại giá mở M1 sau 60 giây, tức trong khoảng 07:01–22:01 giờ VN.
- **06 Risk:** SL cách giá khớp 2 × ATR(14) H1. Rủi ro tới SL (tính cả chi phí) ≤ 0,20% NAV; notional ≤ 1× NAV.
- **07 Trade Management:** không dời SL, không chốt từng phần. Tối đa 1 lệnh/ngày, kể cả khi lệnh đầu chạm SL sớm.
- **08 Exit:** TP ở 2R (R:R 2:1 trên giấy). Nếu chưa chạm TP/SL thì thoát ở giá đóng M1 cuối của 480 phút giữ, muộn nhất 06:01 giờ VN hôm sau. **Lệnh có thể còn mở sau 23:00.**
- **09:** xem cổng bên dưới.

**Chi phí:** phí 0,05% + trượt giá 0,02% mỗi chiều, cộng funding. Với SL 2 ATR, chi phí ước khoảng 0,11R (chưa xác minh).

**Đối chứng:**
- **Chính:** chỉ vào ở mốc dự phòng trong cùng các ngày, cùng cách thoát. So R ròng theo ngày lịch; ngày không có lệnh tính 0R.
- **Chỉ báo cáo:** vào theo chiều D1 lúc 00:01 UTC; tách kết quả nhóm cắt EMA34 và nhóm vào ở mốc dự phòng.

**Cổng (cần đạt tất cả):**

| | Dev [28/05/2020, 28/11/2025) | Holdout [28/11/2025, 28/11/2026) |
|---|---|---|
| Tần suất | Đúng 1 tín hiệu ở 100% số ngày đồng thuận (tính trước khóa vốn); báo thêm độ phủ trên ngày lịch | Như dev, và ≥ 100 lệnh |
| Kỳ vọng ròng | ≥ +0,10R/lệnh | ≥ +0,10R; cận dưới một phía 95% > 0 |
| Chạy lại với phí và trượt gấp đôi | > 0 | Như dev |
| So với đối chứng chính (R/ngày) | Cao hơn | Cận dưới một phía 95% của chênh lệch > 0 |
| Ổn định | Lãi ≥ 4/5 cửa sổ | Lãi ≥ 3/4 quý |
| Drawdown | ≤ 25R; ≤ 5% NAV ở cả hai mức chi phí | Như dev |

- **Giữ vốn trong mô phỏng NAV:** khóa lệnh mới khi NAV giảm ≥ 0,60% so với đầu ngày, hoặc ≥ 2% so với đầu tuần UTC (tuần bắt đầu thứ Hai).
- **Bootstrap:** ghép cặp theo ngày, khối trung bình 14 ngày.
- Đây là lần thử thứ 24, nên dev chỉ dùng để sàng lọc. Holdout chỉ mở khi dev đạt, và chỉ một lần.

**Code tối thiểu:** dùng lại `core.trend_h4`, `core.base`, `outcomes`, `run`. Thêm bộ chọn nến H1 theo D1, khung giờ và mốc dự phòng, cùng phần khóa NAV. Test: ngày mất đồng thuận lúc 04:00 UTC vẫn phải khớp dự phòng lúc 03:01.

**Bot:** chỉ gửi khi luật đã qua kiểm định, đúng định dạng `Symbol, Side, Entry, TP, SL`.

**Người dùng duyệt (28/11/2026):** "Duyệt, chạy dev". Chi tiết cài đặt chốt trước khi chạy, chưa xem kết quả:
- **Khối H4:** nến H1 đóng ở T thuộc khối có giờ T ∈ {0–3}, {4–7}, {8–11}, {12–15} UTC. Trong mỗi khối, H4 (`core.trend_h4`) và D1 đều không đổi, nên mỗi khối hoặc đồng thuận trọn vẹn, hoặc không.
- **Ngày của tín hiệu:** là ngày lịch UTC chứa thời điểm T. Nến đóng lúc 00:00 thuộc ngày mới.
- **Tín hiệu chính:** nến đầu tiên trong khối đồng thuận đầu tiên có `core.base(h1)` = chiều của khối. `core.base` đã bao gồm cú cắt EMA34 theo H4 và điều kiện hai nến liền nhau.
- **Mốc dự phòng:** nếu không có tín hiệu chính, vào ở nến có T = 3, 7, 11 hoặc 15 giờ của khối đó.
- **Mô phỏng:** `core.outcomes(sl_atr=2, bar=1h, hold_min=480, tp_r=2)`; chọn lệnh bằng `core.run(reserve=0)`. Lệnh vào muộn nhất 15:01 UTC, thoát muộn nhất 23:01 UTC, nên không chồng sang ngày sau.
- **Đối chứng chính:** chỉ vào ở mốc dự phòng của cùng khối, mọi thứ khác giữ nguyên. Vì hai bên cùng tập ngày, so R ròng theo ngày lịch tương đương so tổng R.
- **Báo cáo thêm:** đối chứng vào theo chiều D1 lúc 00:01 UTC mỗi ngày (nến H1 đóng 00:00), cùng cách thoát.
- **Mô phỏng NAV:**
  - Lời/lỗ mỗi lệnh = 0,20% × R / (1 + chi phí của lệnh tính theo R), với chi phí theo R = 2 × (phí + trượt) × giá / (2 × ATR H1).
  - Khóa lệnh mới khi NAV < NAV đầu ngày × (1 − 0,6%) hoặc NAV < NAV đầu tuần (thứ Hai) × (1 − 2%).
  - DD theo NAV tính trên các lệnh đã đóng. Biến động trong lúc lệnh còn mở thêm tối đa khoảng rủi ro của một lệnh (0,2% cộng gap), nên không mô phỏng từng phút M1.
- **Nhân đôi chi phí:** chạy lại `outcomes` với phí và trượt gấp đôi.
- **Review của Codex trước khi chạy, đã sửa:**
  - Thêm bước dừng nếu H1 thiếu nến hoặc có nến lỗi, vì khi thiếu nến thì `ffill` sẽ giữ một xu hướng đã cũ.
  - Lệnh nào có cú cắt EMA34 ngay ở giờ dự phòng thì vẫn tính vào nhóm "cắt EMA34".
  - Báo cáo số ngày mà đối chứng dự phòng có lệnh.
  - Chặn lỗi khi đối chứng không có lệnh nào.
- **Review của Codex trước khi chạy, không sửa (kèm lý do):**
  - File H1 có chứa dữ liệu của kỳ holdout, nhưng bị cắt ở mốc 28/11/2025 ngay sau khi đọc, trước mọi phép tính, giống mọi lần thử trước.
  - Trần notional 1× không ràng buộc: với 0,20% rủi ro và SL 2 ATR H1, notional cao nhất trong dev khoảng 0,65× (Codex ước tính).

**Kết quả dev, lần thử #24** (28/11/2026, chạy đúng một lần; chi tiết ở `reports/h1trend_dev.md`, danh sách lệnh ở `reports/h1trend_trades.csv`):
- **Dữ liệu:** H1 và M1 đủ, không lỗi. 1.053/2.010 ngày đồng thuận, tức 52,4%, khớp với số đếm trước khi chạy. Có lệnh ở 100% số ngày đồng thuận.
- **Tín hiệu:** **868/1.053 lệnh (82%) vào ở mốc dự phòng**, chỉ 185 lệnh có cú cắt EMA34 trong khối đồng thuận đầu tiên. Khi H4 đã xếp đúng thứ tự, giá H1 thường đã nằm sẵn bên phía xu hướng của EMA34, nên ít khi có cú cắt.
- **Kết quả:**

  | | Luật #24 | Đối chứng dự phòng |
  |---|---|---|
  | Số lệnh | 1.053 | 1.053 |
  | Win | 41,7% | — |
  | Kỳ vọng | **−0,087R** | −0,082R |
  | Kỳ vọng khi khớp lại với chi phí gấp đôi | −0,182R | — |
  | PF | 0,74 | — |
  | Max DD | 96R | — |
  | Tổng | −91R | −86R |

- **Theo cửa sổ:** cả 5 cửa sổ đều lỗ.
- **Mô phỏng NAV** (0,20% rủi ro/lệnh): NAV còn 0,848, tức **mất 15%**; max DD 16%. Khi chi phí gấp đôi: mất 27%, max DD 27%.
- **Cổng:** đạt 1/7 (tần suất). **Trượt 6 cổng. Dừng luật, holdout vẫn đóng.**
- **Chẩn đoán (không dùng để chấm):**
  - Nhóm cắt EMA34: −0,167R. Nhóm vào ở mốc dự phòng: −0,070R. Tín hiệu cắt EMA34 còn tệ hơn vào theo lịch.
  - LONG −0,089R, SHORT −0,083R.
  - Vào theo chiều D1 lúc 00:01 UTC mỗi ngày: −0,116R.
  - Chi phí trung vị 0,085R.
  - Lệnh thoát theo giờ chiếm 77%, kỳ vọng nhóm này +0,048R; phần lỗ đến từ các lệnh chạm SL.

## 23. Xóa code của toàn bộ luật đã trượt (28/11/2026)
Người dùng chọn "Xóa hết luật trượt" sau khi xem danh sách 24 luật. Cả 24 luật đều trượt.
- **Đã xóa:**
  - `h2rule.py` (#23) và `h1trend.py` (#24). Hai file này chưa từng được commit, nên không còn trong lịch sử git.
  - Trong `core.py`, xóa các hàm tín hiệu: `signals` (A–H), `base`, `trend_h4`, `to_h4`, `on_h1`, `adx`, `funding_block`, `cost_r`, `taker_share`, `space`, `signals_h4d1`, `signals_shock`, `outcomes_shock`. Các test đi kèm cũng bị xóa.
- **Giữ lại:**
  - Trong `core.py`: `ema`, `ema_sma`, `atr`, `resample_full`, `outcomes`, `run`, `metrics`.
  - `data.py`, `bot.py`.
  - Toàn bộ `reports/`, PLAN.md, `discussion_log_*.md`, `paper/journal.md`. Đây là hồ sơ để biết luật nào đã thử và tránh thử lặp.
- **Test:** còn 4 test (`resample_full`, `outcomes`, `truncate`, định dạng tin nhắn), tất cả đều qua.
