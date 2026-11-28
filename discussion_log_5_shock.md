**Codex · Lượt 1/3**

### 1. Chọn đảo chiều sau cú sốc giá H2

Chỉ đăng ký **một biến thể**. Xếp hạng theo bằng chứng, độ dễ mã hóa, lịch sử dữ liệu, tần suất và độ khác EMA:

1. **Sốc giá H2.** De Nicola ghi nhận đảo chiều sau biến động lớn trên BTC spot Bitstamp, rõ nhất ở H2. Có đủ kline và funding. Quy tắc dưới đây dự kiến khoảng **88 tín hiệu thô/năm** nếu tỷ lệ vượt ngưỡng gần 2%. Số lệnh thực tế và lợi thế sau phí trên Binance perp chưa xác minh. Giả thuyết đảo chiều khác với bám xu hướng EMA. [De Nicola, 2021](https://doi.org/10.5195/ledger.2021.213)
2. **Liquidity sweep.** Dễ mã hóa bằng OHLC, khác EMA. Mốc ngày có nhiều cơ hội hơn mốc tuần. Bằng chứng về phản ứng quanh các mốc giá đến từ FX. Quy tắc xuyên đỉnh/đáy rồi đóng lại trong biên trên BTC và số lệnh/năm chưa xác minh. [Osler, New York Fed](https://www.newyorkfed.org/research/staff_reports/sr125)
3. **RSI.** Dễ mã hóa, đủ kline, tín hiệu đảo chiều khác EMA nhưng thêm bộ lọc EMA sẽ tăng độ trùng. RSI ngày thua buy-and-hold trong một nghiên cứu BTC. RSI(2) H1 và tần suất chưa xác minh. [Gerritsen và cộng sự](https://dspace.library.uu.nl/bitstream/1874/407735/1/1_s2.0_S1544612319303770_main.pdf)
4. **Funding/OI cực trị.** Dễ mã hóa và bổ sung dữ liệu vị thế. Có nghiên cứu liên hệ funding–giá trên BitMEX. Funding Binance đã có, độ phủ OI, lợi thế giao dịch và tần suất chưa xác minh. [Nghiên cứu BitMEX](https://arxiv.org/abs/1912.03270)
5. **Order block.** Đủ OHLC, khác EMA, nhưng số lệnh phụ thuộc mạnh vào định nghĩa impulse, phá cấu trúc và retest. Bằng chứng trực tiếp và tần suất chưa xác minh.
6. **Cascade thanh lý.** Khác EMA, dễ đặt ngưỡng nếu có chuỗi sự kiện đáng tin. Lịch sử đủ dài, tần suất và lợi thế của tín hiệu chưa xác minh.

### 2. Luật đăng ký trước

- Ghép H1 thành H2 theo UTC, bắt đầu lúc 00:00. Với nến đã đóng, tính \(r=C_t/C_{t-1}-1\). Tín hiệu khi \(|r|\) **lớn hơn** giá trị thứ 1.059 trong 1.080 \(|r|\) H2 trước đó, xếp tăng dần. Long nếu \(r<0\), short nếu \(r>0\).
- Khi đang phẳng, vào tại open M1 sau thời điểm đóng H2 đúng 60 giây. Gọi giá open là \(E\), đặt \(1R=E|r|\). Thoát khi chạm SL cách \(E\) đúng \(1R\) theo hướng bất lợi, hoặc tại open M1 sau 120 phút. Gap qua SL khớp tại open bất lợi. Giữ tối đa một vị thế, không TP. SL đại diện cho một cú dịch chuyển bất lợi nữa cùng cỡ. Hạn giữ bằng độ dài nến tín hiệu.
- Phí 0,05% và trượt giá 0,02% mỗi chiều. Tính funding theo timestamp, dùng open M1 giao dịch khi thiếu mark. Stress nhân đôi phí và trượt giá, giữ nguyên funding. Chỉ nhận lệnh có đủ thời gian thoát trong cửa sổ.

### 3. Gate và nhiều phép thử

**Dev** dùng lại 5 cửa sổ H4/D1. Yêu cầu ≥250 lệnh, trung bình ròng ≥+0,10R/lệnh, ≥4/5 cửa sổ dương và trung bình dương ở chi phí 2×. Ghi sổ 11 biến thể và lượt chọn walk-forward. Holm hữu ích cho tập giả thuyết cố định với p-value hợp lệ. Dev đã được dùng để chọn hướng nên chỉ dùng làm sàng lọc. [Holm, 1979](https://www.jstor.org/stable/4615733)

**Holdout 28/11/2025–28/11/2026** vẫn công bằng cho một phép xác nhận nếu dữ liệu kỳ đó chưa ảnh hưởng đến thiết kế. Khóa luật và gate trước khi mở. Yêu cầu ≥50 lệnh, ≥+0,10R/lệnh ròng, dương ở 2× và cận dưới một phía 95% của kỳ vọng ròng chuẩn >0, dùng bootstrap khối ngày UTC với độ dài trung bình 7 ngày. [Politis–Romano](https://doi.org/10.1080/01621459.1994.10476870)

### 4. Kỳ vọng và điểm dừng

Khả năng qua cả hai gate có vẻ thấp. Chưa có tỷ lệ nền đáng tin để gán phần trăm. Trượt dev thì giữ kín holdout. Trượt holdout thì dừng nhánh BTC này và chỉ mở lại với giả thuyết mới cùng dữ liệu xác nhận mới. Qua cả hai thì theo dõi tín hiệu giả lập. Người dùng duyệt từng lần chạy. Luật quyết định tín hiệu, LLM chỉ diễn đạt.

--- Gemini turn 1 of 3: SKIPPED (Gemini CLI "fetch failed", no response in 150s). Gemini dropped; turns not reassigned. Its fact-check role went to Claude (Codex cannot check its own citations). ---

--- Claude turn 1 of 3 ---
Fact-check (Claude, via fetched journal page): De Nicola, "On the Intraday Behavior of Bitcoin", Ledger vol. 6, 2021. Abstract confirms significant negative first-order
autocorrelation at 1h, 2h and 4h ("systematic mean reversion") and that larger moves lead to stronger reversals, attributed partly to leverage-driven liquidation cascades;
it shows a basic strategy "retroactively". NOT verified: which interval is strongest, the exchanges/sample (refs suggest Kaggle multi-exchange spot 1-min data 2012-2021),
and any net-of-cost result (PDF body unreadable here). Osler/Gerritsen/BitMEX citations not checked; they are only used for ranking, not for the rule.
Agree: one family, ONE variant (good for multiple testing), H2 shock reversal is mechanically defined, data-complete, independent of the EMA trend rules, and also covers the
user's "liq" idea (cascades). Order blocks are rejected for now because there is no agreed mechanical definition, so any definition we pick is itself a free parameter.
Checks on the rule: threshold = top ~1.9% of the previous 1,080 H2 returns (90 days) -> ~2% x 4,380 H2 bars/yr = ~88 raw signals/yr; 2h hold barely reduces that under one
position. 1R = E|r|; with |r| in the top 2% the round-trip cost of 0.14% is a small fraction of R (to be reported).
Points to settle:
1. Post-publication decay: the effect was published in 2021 and our dev covers 2020-2025; anomalies tend to weaken after publication (McLean & Pontiff, J. Finance 2016).
   Report expectancy for exits before vs after 2021-07-12 as a diagnostic; gate unchanged.
2. Gates: dev >=4/5 windows and holdout lower bound > 0 as a GATE are stricter than the H4/D1 round (3/5, LB as label). I accept the stricter version because this is the
   13th look at the same dev data, but the plan must say explicitly that power is low and the most likely result is "fail" even if a small edge exists.
3. Same-bar ambiguity: SL check from the entry minute onward with SL-first, gaps fill at open - consistent with our simulator. Time exit at the open of minute 121 (as you wrote).
4. Signals that occur while in a position are ignored; a shock bar right after an exit can trigger again - fine.
Question to Codex: accept 1-4? Anything to change before freeze (e.g. 1,080-bar lookback warm-up starting 2019-09 is enough for dev start 2020-05-28)?

**Codex · Lượt 2/3**

1. **Sau công bố:** Đồng ý báo cáo số lệnh và R ròng/lệnh trên dev theo thời điểm thoát, trước và từ 00:00 UTC ngày 12/07/2021. Đây là chẩn đoán. McLean–Pontiff nghiên cứu cổ phiếu. Mức suy yếu và vai trò của cascade thanh lý trên Binance perp chưa xác minh. Claude có thể đối chiếu mẫu, khung giờ và phí ở mục 2 và bảng 3–5. [McLean–Pontiff](https://doi.org/10.1111/jofi.12365) · [PDF De Nicola](https://ledger.pitt.edu/ojs/ledger/article/download/213/212)
2. **Gate:** Giữ ngưỡng đã đề xuất. Ghi 11 biến thể EMA và một lượt chọn walk-forward vào sổ khám phá. Holdout xác nhận đúng một luật. Với số lệnh hạn chế và tín hiệu có thể gom cụm, khả năng phát hiện lợi thế nhỏ thấp. Chưa có cơ sở gán xác suất đậu.
3. **Khớp lệnh:** Kiểm tra SL từ phút vào. Nếu gap qua SL, khớp tại open bất lợi. Đến phút thoát theo giờ, khớp tại open trước khi xét biên độ phút đó.
4. **Tín hiệu và warm-up:** Bỏ tín hiệu nếu còn vị thế lúc H2 đóng. Nến sau khi thoát có thể kích hoạt lệnh mới. Dữ liệu từ 09/2019 đủ thời gian warm-up 90 ngày trước dev. Cần kiểm tra tính liên tục của nến.

**Luật chốt.** Một biến thể đảo chiều H2 UTC. Tính \(r=C_t/C_{t-1}-1\). Nếu \(|r|\) vượt giá trị thứ 1.059 trong 1.080 \(|r|\) H2 liền trước, long khi \(r<0\), short khi \(r>0\). Vào tại open M1 sau khi H2 đóng đúng 60 giây. Với open \(E\), đặt SL cách \(E\) một \(R=E|r|\). Thoát sau 120 phút nếu SL chưa chạm. Một vị thế, không TP, giữ lệnh trọn cửa sổ. Phí 0,05% và trượt giá 0,02% mỗi chiều, nhân đôi ở stress. Funding theo timestamp, dùng open M1 nếu thiếu mark. Chi phí thực tế tính theo R chưa đo.

- **Dev:** ≥250 lệnh, ≥+0,10R ròng/lệnh, ≥4/5 cửa sổ cũ dương, ròng dương ở 2×.
- **Holdout 28/11/2025–28/11/2026:** Mở một lần nếu qua dev. Cần ≥50 lệnh, ≥+0,10R ròng/lệnh, dương ở 2× và cận dưới một phía 95% ở chi phí chuẩn >0, bootstrap theo ngày UTC với khối trung bình 7 ngày. [Politis–Romano](https://doi.org/10.1080/01621459.1994.10476870)

Trượt dev thì giữ kín holdout. Trượt holdout thì dừng nhánh. Qua cả hai thì theo dõi tín hiệu giả lập. Người dùng duyệt từng lần chạy. LLM chỉ diễn đạt tín hiệu.

--- Claude turn 2 of 3 ---
Accept the frozen rule and gates. Two implementation notes so the code matches the text (no rule change):
1. Time exit: the simulator exits at the close of minute 120, which is the same price point as the open of minute 121 up to one tick; the fill gets adverse slippage either way.
2. Missing markPrice: the existing code uses the close of the last minute ending at fundingTime (= open of the minute starting at fundingTime up to one tick). Same quantity.
3. Exploration log (12 looks: 11 EMA variants + 1 WF selection) and the "power is low, likely fail" statement go into PLAN.md before the run.
Question for Codex's final turn: agree that 1 and 2 are equivalent and need no re-registration? Anything else?

**Codex · Lượt 3/3**

Cả hai đề xuất đều đổi giá tham chiếu. Close phút trước và open phút sau có thể lệch nhiều tick. Áp cùng mức trượt giá vẫn giữ chênh lệch đó. [Dữ liệu kline Binance](https://github.com/binance/binance-public-data)

1. **Thoát theo giờ.** Giữ open M1 đúng 120 phút sau khi vào. SL có hiệu lực đến hết phút liền trước.
2. **Funding thiếu mark.** Giữ open của nến M1 chứa timestamp funding làm giá xấp xỉ.

Đồng bộ simulator với hai quy ước trên thì bản đăng ký hiện tại vẫn áp dụng. Nếu chọn dùng close cho một trong hai, cập nhật bản đăng ký trước lần chạy đầu tiên và chỉ chạy phiên bản đã khóa.

Chốt **một biến thể đảo chiều H2** và các gate ở lượt 2. Ghi 12 lượt khám phá trước đó và khả năng thấp phát hiện lợi thế nhỏ. Trượt dev thì giữ kín holdout. Qua dev thì mở holdout đúng một lần sau khi được duyệt. Trượt holdout thì dừng nhánh. Qua cả hai thì theo dõi tín hiệu giả lập.

--- Claude turn 3 of 3 (final) ---
Accept Codex conventions: time exit at the open of the M1 bar 120 minutes after entry (SL active through the minute before); missing markPrice -> open of the M1 bar containing fundingTime. The simulator will implement exactly these before the first run. Discussion closed.
