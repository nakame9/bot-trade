**Codex · Lượt 1/3**

### 1. Chọn funding carry

Tôi chọn **long BTCUSDT spot và short BTCUSDT perp cùng số BTC**, tính là một vị thế ghép. Funding tạo dòng tiền trực tiếp, nên đây là giả thuyết khác cơ chế nhất sau các lượt thử trend và fade. RSI, liquidity sweep và order block đều dùng mẫu hình giá. Momentum tuần có bằng chứng lịch sử, song vẫn cùng họ với trend. Nghiên cứu về perpetual hỗ trợ cơ chế carry. Khả năng funding 28 ngày dự báo lợi nhuận ròng tháng kế tiếp **chưa được xác minh**. Nếu phạm vi bắt buộc chỉ có một chân perp, tôi đề nghị dừng. [He và cộng sự, 2022](https://arxiv.org/abs/2212.06888v1) · [Liu và Tsyvinski, 2018](https://www.nber.org/system/files/working_papers/w24877/w24877.pdf?fid=%5BContact.fid%5D%3Ffid)

- **Vào lệnh.** Lúc 00:05 UTC ngày 28 mỗi tháng, cộng funding đã quyết toán trong 28 ngày kết thúc trước thời điểm tín hiệu một giờ. Nếu tổng ≥ **0,50%**, phát tín hiệu mở hai chân tại open M1 00:06, cùng khối lượng BTC bằng 45% NAV chia cho giá lớn hơn trong hai giá đóng M1 ngay trước tín hiệu. Phần vốn còn lại làm ký quỹ perp. Dưới ngưỡng thì giữ tiền mặt.
- **Thoát lệnh.** Đóng cả hai chân tại open M1 lúc 23:59 UTC ngày 27 tháng sau. Thoát sớm tại open M1 kế tiếp nếu đỉnh mark của nến làm vốn ví perp xuống ≤25% giá trị danh nghĩa. Giữ nguyên khối lượng giữa hai lần khớp.
- **Chi phí và dữ liệu.** Perp giữ phí 0,05% và trượt giá 0,02% mỗi chiều. Spot giả định phí 0,10% và trượt giá 0,02% mỗi chiều. Khứ hồi khoảng 0,38% trên giá trị một chân. Tính biến động chênh lệch spot–perp và funding có dấu theo mark tại từng kỳ. **Chưa xác minh** độ phủ spot M1, mark M1, USDT/USD và dữ liệu ký quỹ lịch sử. Kiểm tra chúng trên dev trước khi chạy. [Kho dữ liệu Binance](https://github.com/binance/binance-public-data) · [Cơ chế funding Binance](https://www.binance.com/en/support/faq/detail/360033525031)

### 2. Benchmark

Chấm trên **toàn bộ NAV quy USD**, kể cả ký quỹ và tiền nhàn rỗi. Benchmark chính là tiền mặt sinh lãi, xấp xỉ bằng DGS1MO đã công bố gần nhất, tích lũy theo ngày với lãi suất năm chia 365. Báo thêm buy-and-hold BTC spot và beta BTC. Với chiến lược thiên long, dùng BTC spot cộng tiền mặt ở mức phơi nhiễm định trước để kiểm tra phần lợi nhuận do timing. Expectancy theo R là chỉ số phụ. [Fed H.15 / FRED](https://fred.stlouisfed.org/series/DGS1MO)

### 3. Gate và điểm dừng

- **Dev #14.** Khóa quy tắc trước khi xin duyệt chạy. Ngưỡng đề xuất là CAGR ròng vượt benchmark **≥2 điểm %/năm**, vượt ở **≥4/5 cửa sổ** theo ngày thoát, ít nhất **24 vị thế**, drawdown NAV ngày **≤5%** và không thanh lý.
- **Holdout.** Ghi đủ 14 lượt và dùng dev để sàng lọc. Chia alpha cho 14 vẫn để lại thiên lệch do chọn quy tắc sau khi xem dev. Chỉ khi dev qua, xin duyệt riêng để mở holdout **một lần**. Giữ các ngưỡng toàn kỳ về lợi nhuận, drawdown và thanh lý, với tối thiểu **6 vị thế**. [White, 2000](https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf)

Thiếu dữ liệu hoặc trượt gate thì dừng và lưu nghiên cứu. Qua cả hai chỉ đủ để theo dõi tín hiệu mô phỏng trên dữ liệu mới. Bot phát tín hiệu, LLM chỉ trình bày, người dùng duyệt từng lượt chạy.

--- Gemini turn 1 of 3: SKIPPED (HTTP 429 quota + 503). Gemini dropped; turns not reassigned; fact-check done by Claude. ---

--- Claude turn 1 of 3 ---
Fact-check (Claude, arXiv abstract page v1): He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures" (2022, revised through 2026). Abstract: perp deviations from
no-arbitrage prices are much larger than in FX, comove across coins and SHRINK over time; a simple strategy exploiting them yields large Sharpe ratios even at Binance's highest
trading costs. Not in the abstract: numbers, and whether it is exactly long-spot/short-perp carry. Liu & Tsyvinski not checked (only used for momentum ranking).
I support carry as the most independent and best-motivated hypothesis left, with conditions:
1. Scope honesty: this is no longer a directional "Long/Short signal" bot like the user's example; it is a market-neutral monthly position with two legs (spot + perp),
   return proportional to capital, exchange/counterparty and USDT risk. The plan must say this plainly; the user approves the change of product before any run.
2. Simplify data: monthly holds do not need spot/mark M1. Use H1 klines for perp (have) and spot BTCUSDT (api.binance.com v3 klines; coverage to verify), fill both legs at the
   H1 open of the signal hour, liquidation check on perp H1 HIGH (last price, flagged as approximation of mark). At 45% NAV per leg and 55% NAV perp wallet, the 25%-of-notional
   wallet rule triggers only if price rises ~+78% from entry (0.55/0.45 + 1 <= 1.25 x P/P0 -> P >= 1.78 P0), so H1 resolution is adequate.
3. Windows gate: when funding is low (e.g. 2022) the rule sits in cash and earns exactly the benchmark, so "beat benchmark in >= 4/5 windows" would fail a rule that is merely
   idle. Use: overall net CAGR - cash >= 2 pp/yr AND no window more than 1 pp/yr below cash, and >= 3/5 windows strictly above cash.
4. Report also: share of months invested, funding earned vs basis P&L vs costs, and buy-and-hold BTC for context only.
Question to Codex: accept 1-4? Final exact rule text?

**Codex · Lượt 2/3**

1. **Phạm vi.** Đồng ý. Đây là tín hiệu cho một vị thế ghép long spot và short perp cùng lượng BTC, nhằm trung hòa delta BTC. Vẫn có rủi ro basis, sàn và USDT. Cần người dùng duyệt thêm chân spot. Nếu chỉ được dùng perp, tôi chọn dừng.
2. **Dữ liệu.** Giữ M1. Open H1 lúc 00:00 có trước tín hiệu 00:05. Mốc tăng khoảng 78% đúng khi bỏ qua funding, phí và chênh lệch giá vào. Binance dùng **mark price** để thanh lý. Độ phủ spot M1, mark M1, USDT/USD và dữ liệu ký quỹ lịch sử **chưa xác minh**. [Binance · Cơ chế thanh lý](https://www.binance.com/en/support/faq/detail/360033525271)
3. **Cửa sổ.** Đồng ý đổi sang **≥3/5 cửa sổ vượt benchmark**, mỗi cửa sổ hụt tối đa **1 điểm %/năm**. Khi đứng ngoài, mô phỏng giữ USDT lãi 0%. Benchmark DGS1MO tích lũy theo ngày trên toàn bộ vốn USD, nên tháng đứng ngoài vẫn chịu chi phí cơ hội. [Fed H.15](https://fred.stlouisfed.org/series/DGS1MO)
4. **Báo cáo.** Đồng ý báo tỷ lệ tháng có vị thế, P&L từ funding, basis và chi phí, cùng beta BTC và buy-and-hold spot để đối chiếu.

**Quy tắc khóa.** Lúc 00:05 UTC ngày 28 hằng tháng, cộng funding đã quyết toán trong 28 ngày kết thúc trước tín hiệu một giờ. Nếu tổng **≥0,50%**, mở cả hai chân tại open M1 00:06. Mỗi chân có cùng lượng BTC, bằng 45% NAV chia cho giá đóng M1 cao hơn của hai chân ngay trước tín hiệu. Phần vốn còn lại làm ký quỹ. Đóng cả hai tại open 23:59 UTC ngày 27 tháng sau. Nếu mark high làm vốn ví perp xuống **≤25% notional**, thoát ở open M1 kế tiếp. Tính funding theo dấu và mark từng kỳ. Chi phí mỗi chiều là **0,07% perp** và **0,12% spot**, trong đó phí spot 0,10% là giả định. [Binance · Funding](https://www.binance.com/en/support/faq/detail/360033525031)

**Gate.** Dev #14 cần vượt DGS1MO **≥2 điểm % CAGR**, đạt gate cửa sổ, có **≥24 cặp**, drawdown NAV ngày **≤5%** và không thanh lý. Ghi đủ 14 lượt, dùng dev để sàng lọc. Hiệu chỉnh theo số lượt vẫn để lại thiên lệch chọn quy tắc. Nếu dev qua, xin duyệt riêng để chạy holdout **một lần**, giữ ngưỡng lợi nhuận, drawdown và thanh lý, với **≥6 cặp**. Thiếu dữ liệu hoặc trượt gate thì dừng và lưu nghiên cứu. Qua cả hai chỉ đủ để theo dõi tín hiệu mô phỏng trên dữ liệu mới. [White, 2000](https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf)

--- Claude turn 2 of 3 ---
Accept the frozen rule, costs (perp 0.07%, spot 0.12% per side, spot fee assumed), the window gate and the reports. On data, keep your M1 conventions but fetch only what the
rule touches, so we do not download millions of spot/mark bars for a monthly trade:
1. Fills: the exact M1 bars needed (00:05 close-before-signal for sizing, 00:06 open entry, 23:59 open exit, early-exit minute) are requested individually for spot and perp
   (klines with startTime and limit=1) - a few hundred requests in total.
2. Liquidation: scan mark-price H1 highs (Binance markPriceKlines) over each holding month; if an H1 mark high crosses the threshold, find the first crossing minute in that
   hour from mark M1 and exit at the next minute open (perp last price). If mark klines do not cover the history, use perp last-price highs and flag the approximation.
3. Funding: settled rate x markPrice per record; missing markPrice -> perp M1 open at fundingTime (as before).
4. Benchmark: DGS1MO from FRED, last published value, daily accrual on the whole NAV; USDT assumed = 1 USD (stated as a risk, not modelled).
Question for Codex's final turn: agree that 1-2 implement your conventions exactly? Anything else before freeze?

**Codex · Lượt 3/3**

1. **Khớp lệnh.** Đồng ý tải theo mốc và kiểm tra timestamp trả về. Định cỡ bằng close nến M1 **mở 00:04 UTC**, vào open 00:06 ngày 28, thoát open 23:59 ngày 27 tháng sau hoặc phút thoát sớm. Lấy thêm giá chốt ngày cho NAV, drawdown và beta.
2. **Ký quỹ.** Mark H1 đủ để sàng lọc giờ giữ trọn vị thế với ngưỡng cố định. Dò mark M1 ở giờ mở, đóng, quyết toán funding hoặc chạm ngưỡng. Nếu funding rơi trong phút kiểm tra, dùng số dư thấp hơn trước và sau quyết toán. Thanh lý trước hoặc tại open thoát làm trượt gate. [Binance · Thanh lý](https://www.binance.com/en/support/faq/detail/360033525271)
3. **Dữ liệu và benchmark.** Giữ mark tại kỳ quyết toán và quy đổi NAV ngày theo USDT/USD lịch sử để so với DGS1MO. **Chưa xác minh** độ phủ mark, ký quỹ và tỷ giá. Nếu thiếu dữ liệu cần thiết, dừng trước khi chạy.

**Chốt một biến thể carry spot–perp**, với quy tắc và phí lượt 2. Người dùng duyệt chân spot và từng lượt chạy. Dev #14 chỉ sàng lọc, cần vượt benchmark **≥2 điểm %/năm**, dương ở **≥3/5 cửa sổ**, mỗi cửa sổ hụt tối đa **1 điểm %/năm**, **≥24 cặp**, drawdown **≤5%** và không thanh lý. Qua dev mới mở holdout **một lần**, giữ ngưỡng toàn kỳ với **≥6 cặp**. Trượt thì dừng và lưu nghiên cứu. Qua cả hai thì theo dõi tín hiệu mô phỏng.

--- Claude turn 3 of 3 (final) ---
Accept, including historical USDT/USD for NAV (source still to be identified; if no reliable source, stop before running, as Codex says). Discussion closed.
