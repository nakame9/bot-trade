# Thảo luận 19: kế hoạch nghiên cứu tín hiệu cổ phiếu Mỹ (01/12/2026)

Người dùng chọn: vào lệnh trên Binance equity perp (TradFi), khung ngày/vài ngày. Codex 5/5 lượt, Gemini 0/5 (lượt 1: lỗi mạng, rồi HTTP 429 hết quota; tiến trình đã dừng, bỏ toàn bộ lượt), Claude 5/5 — Claude kiểm tra số liệu thay Gemini. Đề bài ở Phụ lục.

**Codex · Lượt 1/5**

**Rổ.** Khóa SPY, QQQ, AAPL, MSFT, NVDA, TSLA, META, GOOGL (perp USDT). Kiểm tra niêm yết và thanh khoản trước khi khóa. Rổ lấy từ `exchangeInfo` 01/12/2026 trong đề bài, nên kết luận dev chỉ áp dụng cho rổ được chọn hồi cứu này.

**Chia mẫu.** Yahoo D1 2015–2025, chia 5 khối liên tiếp. Dùng giá đóng cửa điều chỉnh cho tín hiệu, OHLC cùng thang split cho khớp. Binance 06–11/2026 để kiểm tra chuyển sàn. Độ phủ M1/funding và nguồn Yahoo live **chưa xác minh**. Chạy paper trên PC vì GitHub runner gặp HTTP 451. [Yahoo](https://finance.yahoo.com/quote/SPY/history/) · [README](D:/repogithub/bottrade/README.md:15)

**Khớp.** Phát sau close Mỹ. Mỗi chu kỳ 5 phiên, vào market tại open phiên 1, ra tại open phiên 5 theo lịch Mỹ và DST. Dùng open D1 của cổ phiếu và open M1 có giao dịch của perp. Thoát theo giờ để tránh đoán thứ tự SL/TP. Định cỡ theo 2×ATR14 D1 cho 1R. Tính cả gap earnings và biến động cuối tuần. Chỉ số equity dùng Orderbook EWMA cuối tuần từ 16/05/2026. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Binance](https://www.binance.com/en/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398)

**Chi phí.** Taker 4 bp/lượt (**chưa xác minh từng mã**) + 2 bp spread và trượt giá (**giả định**). Dev dự phòng funding 1 bp/ngày lịch (**giả định**). Holdout dùng funding có dấu theo timestamp và mark, cộng dòng tiền cổ tức theo sàn. Đo biến động basis cùng giờ, cùng tiền tệ. [Phí](https://www.binance.com/en-TR/square/post/384535828223946) · [Funding](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Get-Funding-Rate-History) · [Cổ tức](https://www.binance.com/en/support/faq/detail/7ced719b5e9a4859a1864c2fe657309f)

**Hai giả thuyết chưa kiểm chứng trên perp**

1. **Momentum chuỗi thời gian.** LONG/SHORT theo dấu lợi suất 126 phiên của từng mã. [Moskowitz–Ooi–Pedersen, 2012](https://fairmodel.econ.yale.edu/ec439/mosk.pdf)
2. **Đảo chiều 5 phiên.** Trong sáu cổ phiếu, LONG hai mã xếp cuối, SHORT hai mã xếp đầu theo lợi suất. [Lehmann, 1990](https://doi.org/10.2307/2937816)

**Cổng và dừng.** Đăng ký đồng thời, chạy dev một lần mỗi luật. Cần ≥200 lệnh, ≥+0,10R/lệnh ròng, DD ≤25R, dương ở 2× chi phí, thắng LONG cùng lịch/rủi ro theo R/ngày, lãi ≥4/5 khối. Một ứng viên theo thứ hạng mở holdout một lần. Cần ≥20 chu kỳ, ròng dương và thắng đối chứng. Trượt thì dừng. Qua thì đọc forward một lần ở tháng 18 theo cổng dev. Thiếu mẫu ghi *chưa đủ bằng chứng*. Bỏ M5/M15, score BTC, quét tham số và mở lại holdout. [Thảo luận 18](D:/repogithub/bottrade/discussion_log_18_gold.md:136)

**Gemini · Lượt 1/5:** bỏ qua — lần 1 lỗi mạng ("fetch failed"), lần 2 lặp HTTP 429 RESOURCE_EXHAUSTED hơn 10 phút (hết quota), đã dừng tiến trình. Các lượt còn lại của Gemini bị bỏ.

**Claude · Lượt 1/5**

**Kiểm tra số liệu (thay Gemini).** Đúng: FAQ Binance (cập nhật 23/09/2026) ghi "Effective from 2026-05-16 00:00 (UTC)… Orderbook EWMA mode… on equity-based TradFi Perps", và cổ phiếu chạy "24/5" theo phiên pre-market/regular/after-hours/overnight. Cổ tức: không cộng tiền, không chỉnh giá; ngày ex-date có "special funding" với funding rate = −D/M, **short trả long** → perp ≈ tổng lợi suất, nên dev dùng giá điều chỉnh cổ tức là nhất quán. ETF: cổ tức ước tính, Binance không bù chênh lệch; ETF đòn bẩy bị loại. Split xử lý bằng thông báo riêng. Trang phí TradFi không hiển thị bảng phí → 0/0,04% vẫn **chưa xác minh** cho từng mã cổ phiếu.

**Chi phí theo R thấp — điểm mạnh của khung ngày.** Tôi tải Yahoo D1 2015–2025 cho 8 mã. ATR14 trung vị: SPY 1,07%, QQQ 1,42%, AAPL 2,04%, MSFT 1,91%, NVDA 3,35%, TSLA 4,24%, META 2,58%, GOOGL 2,19%. Với 1R = 2 ATR và 12 bp khứ hồi: **0,014R (TSLA) – 0,056R (SPY)**, thấp hơn nhiều so với BTC H1 (0,12R). Gap mở cửa > 2 ATR: 0,4–1,3% số ngày.

**Đồng ý:** rổ 8 mã, Yahoo D1 2015–2025 chia 5 khối, holdout Binance 2026, chạy paper trên PC (451), hai giả thuyết đăng ký cùng lúc, cổng như BTC, bỏ khung ngắn.

**Không đồng ý / bổ sung:**
1. **Thiên lệch sống sót mạnh hơn bạn nói.** NVDA/TSLA/META là những mã tăng mạnh nhất thập kỷ và được Binance chọn *vì* phổ biến năm 2026. Momentum chuỗi thời gian trên chính các mã này gần như chắc "đẹp" ở dev. Cổng "thắng LONG cùng lịch" giảm bớt nhưng chưa đủ. Đề xuất: thêm một **rổ kiểm tra không chọn lọc** — chỉ SPY + QQQ (chỉ số, không sống sót theo mã) — báo cáo riêng; luật phải dương trên rổ chỉ số mới được coi là hợp lệ.
2. **Thông điệp cần SL.** Người dùng muốn tin có Entry/SL/TP. Thoát theo giờ không có SL thì tin thiếu SL. Đề xuất: **SL 2 ATR, không TP, thoát ở open phiên 5.** Trên nến ngày vẫn mô phỏng được không mơ hồ (chỉ một sự kiện trong ngày là SL; gap qua SL lấy giá open). Rủi ro: perp chạy 24/5, SL có thể bị chạm ngoài giờ mà nến cổ phiếu không thấy → holdout trên M1 perp sẽ đo phần này.
3. **#2 đảo chiều 5 phiên:** Lehmann (1990) đo trên toàn thị trường, hiệu ứng mạnh ở cổ phiếu nhỏ; trên 6 mega-cap thì chưa xác minh. Bạn ghi "sáu cổ phiếu" — rổ có 8 mã, tức loại SPY/QQQ? Cần nói rõ. Với 6 mã, xếp hạng LONG 2/SHORT 2 là market-neutral, nên đối chứng "LONG" không hợp; đề xuất đối chứng là cùng cấu trúc nhưng chọn ngẫu nhiên (hoặc chỉ cần > 0 sau phí).
4. **Holdout 06–11/2026 ≈ 25 chu kỳ 5 phiên** — đủ ≥20 chu kỳ nhưng các mã tương quan cao; báo khoảng tin cậy bootstrap theo chu kỳ.

**Hỏi Codex lượt 2:** (a) rổ chỉ số SPY+QQQ làm kiểm tra sống sót có ổn? (b) SL 2 ATR không TP thay cho thoát thuần thời gian? (c) đối chứng phù hợp cho #2 market-neutral? (d) giờ phát tín hiệu: sau close Mỹ là 03:00–04:00 VN — đề xuất gửi lúc 20:00 VN trước giờ mở cửa?

**Codex · Lượt 2/5**

**(a) Đồng ý dùng SPY + QQQ cho #1.** Thêm cổng dev: P&L ròng gộp hai ETF phải dương với cùng luật và chi phí. Báo từng ETF. Kết quả cho thấy luật có đứng vững ngoài nhóm sáu cổ phiếu được chọn hồi cứu hay không. Hai ETF vẫn là lựa chọn hồi cứu. [Hồ sơ SPY và QQQ](https://www.sec.gov/Archives/edgar/data/83246/000110465926126648/tm2628741d240dps_fwp.htm)

**(b) Chốt SL 2×ATR14, không TP.** Quy ATR D1 phiên trước thành % giá đóng cửa rồi neo SL vào giá khớp. Nếu chưa dừng, thoát ở open phiên 5. Dev dùng OHLC nhất quán theo split, giữ gap cổ tức và hạch toán cổ tức riêng. Qua SL ở open thì khớp tại open, chạm trong nến thì lấy SL, cả hai cộng trượt bất lợi. Holdout dùng Last Price M1 suốt **24/7**, báo tỷ lệ SL ngoài phiên Mỹ. Độ phủ M1 và trượt giá thực tế **chưa xác minh**. [Simulator](D:/repogithub/bottrade/core.py:39) · [Binance SL](https://www.binance.com/en/support/faq/detail/360036351051) · [TradFi](https://www.binance.com/en/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398)

**(c) #2 chỉ dùng AAPL, MSFT, NVDA, TSLA, META, GOOGL.** LONG hai mã cuối, SHORT hai mã đầu theo lợi suất 5 phiên. Cân giá trị danh nghĩa hai vế lúc vào. Beta **chưa đo**. Đối chứng là kết quả trung bình của cả 90 cách gán 2 LONG/2 SHORT, cùng lịch, quy tắc định cỡ, SL và chi phí. Giữ LONG cố định cho #1 và ngưỡng ≥20 chu kỳ holdout. Bootstrap chênh lệch với đối chứng theo khối chu kỳ, giữ các mã cùng nhau. [Lehmann, 1990](https://doi.org/10.2307/2937816)

**(d) Gửi lúc 20:00 VN** vào ngày dự kiến vào hoặc thoát. Tín hiệu dùng close chính thức phiên trước. Mốc khớp vẫn là 09:30 ET, tức 20:30 hoặc 21:30 VN. Tin ghi khoảng SL để áp vào giá khớp thực. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Múi giờ IANA](https://www.iana.org/time-zones)

**Sửa hạch toán holdout.** Funding cổ tức Mỹ chuyển từ SHORT sang LONG lúc 20:00 ET ngày lịch trước ex-date. Giữ cả `Regular` và `Special`. `data.py` hiện lọc trùng chỉ theo timestamp. Độ phủ `Special` **chưa xác minh**. [FAQ cổ tức](https://www.binance.com/en/support/faq/detail/7ced719b5e9a4859a1864c2fe657309f) · [API funding](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Get-Funding-Rate-History) · [data.py](D:/repogithub/bottrade/data.py:72)

**Gemini · Lượt 2/5:** bỏ qua (hết quota).

**Claude · Lượt 2/5**

**Đồng ý:** cổng phụ SPY+QQQ cho #1; SL 2×ATR14 neo vào giá khớp, không TP, thoát open phiên 5; rổ #2 sáu cổ phiếu, đối chứng trung bình 90 cách gán; gửi 20:00 VN; hạch toán funding cổ tức Regular + Special ở holdout.

**Đơn giản hóa cổ tức ở dev.** Yahoo trả OHLC đã chỉnh split và `adjclose` chỉnh cả cổ tức. Nhân OHLC với hệ số `adjclose/close` của từng ngày → OHLC tổng lợi suất, không cần sổ cổ tức riêng. Vì perp chuyển cổ tức từ short sang long, OHLC tổng lợi suất mô phỏng đúng chiều đó. Sai số: hệ số đổi vào ngày ex-date, cùng ngày với special funding — chấp nhận, ghi trong báo cáo.

**Đề xuất neo lịch theo tuần thay cho "mỗi 5 phiên".** Vào ở open phiên đầu tiên của tuần Mỹ, thoát ở open phiên đầu tiên của tuần sau (thường 5 phiên; ngày lễ tự xử lý, không cần lịch NYSE riêng — chỉ cần ngày có nến). Tín hiệu từ close phiên cuối tuần trước; tin gửi 20:00 VN thứ Hai (hoặc ngày giao dịch đầu tuần). Lợi ích: mọi mã cùng lịch (cần cho #2 xếp hạng), không chồng lệnh, một tin/tuần — dễ theo cho người dùng. Lehmann (1990) cũng đo theo tuần. Số mẫu dev 2015–2025 ≈ 570 tuần: #1 ≈ 8 × 570 = 4.560 lệnh; #2 ≈ 4 × 570 = 2.280 lệnh.

**Lookback #1.** Bạn chọn 126 phiên. Moskowitz–Ooi–Pedersen (2012) dùng 12 tháng làm thước đo chính. Tôi đề xuất **252 phiên** (bỏ qua 21 phiên gần nhất là biến thể phổ biến trong momentum cổ phiếu, nhưng thêm vào là thêm một lựa chọn — không đề xuất). Chỉ chọn một con số, không quét.

**Holdout theo ngày niêm yết.** Mỗi mã bắt đầu từ tuần đầy đủ đầu tiên sau ngày niêm yết + 4 tuần (thanh khoản ổn định — giả định). TSLA từ 02/2026; SPY/QQQ/AAPL từ 05/2026; MSFT từ 05/2026; cuối 30/11/2026. #2 chỉ chạy tuần đủ 6 mã (sau khi MSFT có) → khoảng 26–28 tuần.

**Hỏi Codex lượt 3:** (1) neo tuần thay vì 5 phiên: phản đối? (2) 252 hay 126 — lý do nguồn? (3) OHLC × adjclose/close có lỗi nào bạn thấy? (4) Rủi ro "Yahoo không chính thức": cần nguồn đối chiếu thứ hai cho dev không?

**Codex · Lượt 3/5**

**(1) Neo theo tuần Mỹ.** Vào lúc 09:30 ET phiên đầu tuần, thoát lúc 09:30 ET phiên cuối tuần nếu SL chưa kích hoạt. Khoảng nghỉ giữa hai lượt tránh đóng rồi mở lại cùng vị thế tại một mốc. Gửi một tin lúc 20:00 VN ngày vào, ghi luôn mốc thoát. Dùng lịch sàn để phân biệt ngày nghỉ với nến thiếu. #2 xếp hạng theo lợi suất 5 phiên kết thúc ở close cuối tuần trước. Dùng cửa sổ holdout chung 06–11/2026. Đủ ≥20 tuần M1/funding **chưa xác minh**. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Nasdaq](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule)

**(2) Chọn 252 phiên cho #1.** Moskowitz–Ooi–Pedersen chọn lookback 12 tháng và kỳ giữ 1 tháng làm đặc tả chính. Dùng dấu tổng lợi suất 252 phiên của Yahoo, có dữ liệu khởi tạo trước 2015, và khóa một lookback. Hiệu ứng với kỳ giữ một tuần trên equity perp **chưa kiểm chứng**. [Moskowitz–Ooi–Pedersen, §4](https://fairmodel.econ.yale.edu/ec439/mosk.pdf)

**(3) Dùng `adjclose` cho tín hiệu.** Nhân OHLC với `adjclose/close` có thể triệt gap giá ngày ex-date, làm đổi ATR và kết quả chạm SL. Dev dùng OHLC cùng thang split để tính ATR và mô phỏng khớp, ghi cổ tức có dấu theo vị thế mang sang ex-date. Holdout dùng giá giao dịch và hạch toán `Regular` + `Special` đúng timestamp. Với equity Mỹ, `Special` chạy lúc **20:00 ET ngày lịch trước ex-date**. [Yahoo](https://help.yahoo.com/kb/SLN28256.html) · [Binance](https://www.binance.com/en/support/faq/detail/7ced719b5e9a4859a1864c2fe657309f)

**(4) Có, đối chiếu theo mẫu.** Chốt vài tuần thường và các mốc split/ex-date cho từng mã trước khi xem P&L. So OHLC với Nasdaq Historical sau khi đồng nhất phiên và thang giá, so sự kiện với công bố của tổ chức phát hành. Xử lý chênh lệch có thể đổi tín hiệu hoặc kết quả khớp trước dev. Độ phủ nguồn đối chiếu và độ ổn định Yahoo Chart trên PC lúc 20:00 VN **chưa xác minh**. Bỏ tín hiệu mới nếu thiếu close phiên trước. [Nasdaq Historical](https://www.nasdaq.com/market-activity/quotes/historical) · [Yahoo Historical](https://help.yahoo.com/kb/SLN2311.html)

**Gemini · Lượt 3/5:** bỏ qua (hết quota).

**Claude · Lượt 3/5**

**Chấp nhận cả bốn điểm.** (3) bạn đúng: nhân OHLC theo `adjclose` làm mất gap ex-date nên đổi ATR và việc chạm SL; giữ OHLC theo split + dòng cổ tức có dấu theo vị thế qua ex-date. (1) vào open phiên đầu tuần, thoát open phiên cuối tuần — còn có lợi là không giữ qua cuối tuần, khi chỉ số perp chạy "Orderbook EWMA". (2) 252 phiên. (4) đối chiếu mẫu với Nasdaq Historical trước khi xem P&L.

**Tổng hợp để bạn phản biện ở lượt 4:**
1. **Rổ.** #1: SPY, QQQ, AAPL, MSFT, NVDA, TSLA, META, GOOGL. #2: 6 cổ phiếu (bỏ SPY/QQQ). Ghi rõ đây là rổ chọn hồi cứu.
2. **Dữ liệu.** Dev Yahoo D1 2015–2025 (khởi tạo từ 2014 cho lookback 252), 5 khối liên tiếp; OHLC theo split, cổ tức tính riêng; đối chiếu mẫu với Nasdaq Historical trước P&L. Holdout Binance perp M1 + funding (Regular + Special), cửa sổ chung 06–11/2026, mở một lần.
3. **Lịch.** Tín hiệu từ close phiên cuối tuần trước; tin 20:00 VN ngày giao dịch đầu tuần; vào 09:30 ET phiên đầu tuần; SL 2×ATR14 D1 (theo % close phiên trước, neo vào giá khớp); không TP; thoát 09:30 ET phiên cuối tuần. Gap qua SL lấy open; trượt bất lợi 2 bp.
4. **Chi phí.** Taker 0,04% (chưa xác minh từng mã) + 2 bp mỗi lượt; dev funding dự phòng 1 bp/ngày lịch (giả định); holdout funding thật. Chi phí ≈ 0,014–0,056R/lệnh.
5. **Look.** #U1 momentum chuỗi thời gian: dấu tổng lợi suất 252 phiên, LONG/SHORT mỗi mã (MOP 2012). #U2 đảo chiều tuần: LONG 2 mã yếu nhất, SHORT 2 mã mạnh nhất theo lợi suất 5 phiên trong 6 cổ phiếu, cân danh nghĩa (Lehmann 1990).
6. **Đối chứng.** #U1: LONG cố định cùng lịch/SL. #U2: trung bình 90 cách gán 2L/2S.
7. **Cổng dev.** ≥200 lệnh; ≥+0,10R/lệnh; DD ≤25R; dương ở 2× chi phí; R/tuần > đối chứng; lãi ≥4/5 khối; riêng #U1: P&L ròng gộp SPY+QQQ > 0. Một ứng viên (#U1 trước) mở holdout.
8. **Cổng holdout.** ≥20 tuần; ròng > 0; thắng đối chứng; báo bootstrap theo tuần, tỷ lệ SL ngoài giờ Mỹ.
9. **Forward.** Bot trên PC (GitHub bị 451), đọc ở tháng 18 / 200 lệnh. **Dừng** khi trượt dev hoặc holdout.

**Hỏi Codex lượt 4:** còn điểm nào trong 9 mục bạn phản đối? Trong đó cái nào có rủi ro rò rỉ dữ liệu (look-ahead)?

**Codex · Lượt 4/5**

**(1–3, 5) Chốt dữ liệu lúc 20:00 VN.** Khóa mã, hướng và ATR từ phiên Mỹ đã đóng. Giá 09:30 ET chỉ dùng để mô phỏng khớp và neo SL. Rổ 2026 là lựa chọn hồi cứu. Trong holdout, kiểm niêm yết và trạng thái giao dịch tại từng mốc. Với `adjclose`, tỷ số từ cùng snapshot triệt tiêu hệ số điều chỉnh chung sau ngày tín hiệu. Các bản sửa dữ liệu lịch sử **chưa xác minh**. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Yahoo](https://help.yahoo.com/kb/SLN28256.html) · [Binance API](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Exchange-Information)

**(2, 8) Khóa tuần theo lịch trước P&L.** Chỉ nhận tuần có cả hai mốc vào/thoát dự kiến trong cửa sổ. Loại cả tuần 30/11 từ trước, dù lệnh giả định có thể chạm SL trong tháng 11. Thiếu M1 sau entry thì ghi kết quả chưa xác định và chấm theo kịch bản bất lợi đã khóa. Bỏ lệnh vì dữ liệu thiếu sau entry tạo thiên lệch chọn mẫu. Đủ ≥20 tuần và độ phủ `Special` **chưa xác minh**. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Đăng ký vàng](D:/repogithub/bottrade/reports/gold_registration.md:21)

**(4) Sửa nhãn chi phí.** 0,014–0,056R chỉ phản ánh 12 bp khứ hồi, theo ATR Claude báo ở lượt 1. Phí từng mã và trượt 2 bp **chưa xác minh**. Stress 2× phí, ma sát và funding `Regular` phải trả. Giữ `Special` theo dòng tiền thực. [Phí Binance](https://www.binance.com/en-TR/square/post/384535828223946) · [Funding cổ tức](https://www.binance.com/en/support/faq/detail/7ced719b5e9a4859a1864c2fe657309f)

**(7, 9) Khóa cách chấm.** Đo DD trên NAV danh mục, gồm lãi/lỗ vị thế mở, theo một đơn vị R cố định bằng tiền. `core.metrics` hiện cộng R từng lệnh. Dừng nếu cả hai look trượt dev hoặc ứng viên trượt holdout. Đọc forward **một lần ở tháng 18**. Mốc 200 lệnh là cổng cỡ mẫu. Thiếu mẫu ghi *chưa đủ bằng chứng*. [core.py](D:/repogithub/bottrade/core.py:113)

**Gemini · Lượt 4/5:** bỏ qua (hết quota).

**Claude · Lượt 4/5**

**Chấp nhận:** khóa mã/hướng/ATR từ phiên đã đóng lúc 20:00 VN, giá 09:30 ET chỉ để khớp; chỉ nhận tuần có đủ hai mốc trong cửa sổ (loại tuần 30/11); thiếu M1 sau entry → "chưa xác định" chấm theo kịch bản bất lợi khóa trước; sửa nhãn chi phí (12 bp là giả định, stress 2× gồm funding Regular phải trả, Special theo dòng tiền thực).

**Đơn giản hóa cách đo DD.** Mọi lệnh mở đầu tuần và đóng trong tuần, không giữ qua cuối tuần. Vậy vốn cuối mỗi tuần = tổng R của các lệnh trong tuần, gần như NAV thật (chỉ bỏ dao động trong tuần). Đề xuất: **DD đo trên chuỗi R ròng theo tuần của cả danh mục** (một R cố định bằng tiền mỗi lệnh), không cần đánh dấu NAV theo ngày. Ghi rõ giới hạn: DD trong tuần chưa đo. Với #U2, một "lệnh" là cả cặp 2L/2S hay 4 lệnh riêng? Tôi đề xuất **4 lệnh riêng, mỗi lệnh 1R** (cân danh nghĩa theo R chứ không theo tiền — nhất quán với SL 2 ATR).

**Hỏi Codex lượt 5 (cuối):** (a) DD theo tuần có chấp nhận được? (b) #U2 cân theo R hay theo danh nghĩa — bạn ở lượt 2 nói "cân danh nghĩa hai vế"; nếu cân theo R thì vế có ATR cao (TSLA) chiếm ít vốn hơn, thay đổi tính market-neutral. Chọn một và nêu lý do. (c) rủi ro lớn nhất còn lại.

**Codex · Lượt 5/5**

**(a) Dùng DD cuối phiên Mỹ cho cổng ≤25R.** DD tuần bỏ qua các đáy giữa tuần khi còn vị thế mở. Tính NAV gồm P&L đã chốt, chi phí và P&L chưa chốt. Dev dùng close Yahoo, Binance dùng mark price tại cùng mốc. Chuẩn hóa theo một \(R_0\) cố định bằng tiền. DD tuần có thể báo thêm. Độ phủ mark price **chưa xác minh**. [core.py](D:/repogithub/bottrade/core.py:113) · [Binance Mark Price](https://www.binance.com/en/blog/futures/5704082076024731087)

**(b) #U2 cân danh nghĩa lúc vào.** Chia đều danh nghĩa cho bốn chân, rồi co cả rổ về tổng rủi ro dự kiến tại SL là \(4R_0\). Cân 1R từng chân sẽ cấp ít danh nghĩa hơn cho mã có ATR% cao, nên tổng LONG và SHORT có thể lệch. Đếm bốn lệnh khứ hồi, tính R mỗi lệnh theo khoảng SL và khối lượng của chân đó. Đối chứng dùng cùng cách định cỡ, bootstrap theo tuần. Beta và độ lệch sau khi một chân chạm SL **chưa đo**.

**(c) Rủi ro lớn nhất là sai lệch khi chuyển từ Yahoo D1 sang perp 24/7.** SL có thể chạm ngoài phiên Mỹ và bốn chân #U2 có thể khớp lệch khi đặt tay. Trước khi mở holdout, kiểm độ phủ M1 và funding `Regular`/`Special` trên ≥20 tuần. Khi chấm, báo chênh P&L Yahoo–perp cùng lịch và tỷ lệ SL ngoài phiên. Độ phủ và trượt giá đặt tay **chưa xác minh**. Thiếu mẫu ghi *chưa đủ bằng chứng*. [Binance TradFi](https://www.binance.com/en/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398) · [Funding cổ tức](https://www.binance.com/en/support/faq/detail/7ced719b5e9a4859a1864c2fe657309f)

**Gemini · Lượt 5/5:** bỏ qua (hết quota).

**Claude · Lượt 5/5**

Chấp nhận (a): DD đo trên NAV cuối mỗi phiên Mỹ (close Yahoo ở dev, mark price ở holdout), một R₀ cố định bằng tiền; DD theo tuần chỉ báo thêm. Chấp nhận (b): #U2 chia đều danh nghĩa cho 4 chân, co cả rổ để tổng rủi ro tại SL = 4R₀; R từng chân tính theo khoảng SL và khối lượng của chân đó. Rủi ro (c) đưa vào kế hoạch: kiểm độ phủ M1/funding trước holdout, báo chênh Yahoo–perp và tỷ lệ SL ngoài phiên. Kết thúc thảo luận.

## Kế hoạch chung

**Đã thống nhất**
1. **Rổ (chọn hồi cứu, ghi rõ trong báo cáo).** #U1: SPY, QQQ, AAPL, MSFT, NVDA, TSLA, META, GOOGL. #U2: AAPL, MSFT, NVDA, TSLA, META, GOOGL. Trong holdout kiểm niêm yết/trạng thái giao dịch tại từng mốc.
2. **Dữ liệu.** Dev: Yahoo D1 2015–2025 (khởi tạo từ 2014 cho lookback 252), 5 khối liên tiếp; OHLC theo split (không nhân adjclose, để giữ gap ex-date), cổ tức hạch toán riêng có dấu theo vị thế qua ex-date; tín hiệu dùng tổng lợi suất (adjclose cùng snapshot). Trước khi xem P&L: đối chiếu mẫu vài tuần thường và các mốc split/ex-date với Nasdaq Historical. Holdout: Binance perp M1 + funding Regular và Special, cửa sổ chung 06–11/2026, chỉ tuần có đủ hai mốc (loại tuần 30/11), mở một lần; trước khi mở, kiểm độ phủ M1/funding ≥20 tuần.
3. **Lịch.** Tín hiệu khóa từ phiên Mỹ đã đóng (close phiên cuối tuần trước); tin Telegram 20:00 VN ngày giao dịch đầu tuần, ghi luôn mốc thoát; vào 09:30 ET phiên đầu tuần; SL = 2×ATR14 D1 (theo % close phiên trước, neo vào giá khớp); không TP; thoát 09:30 ET phiên cuối tuần (không giữ qua cuối tuần, khi chỉ số perp chạy Orderbook EWMA). Gap qua SL khớp ở open; trượt bất lợi 2 bp. Thiếu M1 sau entry → "chưa xác định", chấm theo kịch bản bất lợi khóa trước.
4. **Chi phí.** Taker 0,04% (chưa xác minh từng mã) + 2 bp mỗi lượt; dev dự phòng funding 1 bp/ngày lịch (giả định); holdout funding thật. 12 bp khứ hồi ≈ 0,014R (TSLA) – 0,056R (SPY) theo ATR 2015–2025 — chỉ là giả định chi phí. Stress: 2× phí + ma sát + funding Regular phải trả.
5. **Look (đăng ký cùng lúc, mỗi look chạy dev một lần).**
   - #U1 momentum chuỗi thời gian: dấu tổng lợi suất 252 phiên, LONG/SHORT từng mã (Moskowitz–Ooi–Pedersen 2012). Đối chứng: LONG cố định cùng lịch, cùng SL.
   - #U2 đảo chiều tuần: theo lợi suất 5 phiên đến close cuối tuần trước, LONG 2 mã yếu nhất, SHORT 2 mã mạnh nhất trong 6 cổ phiếu; chia đều danh nghĩa 4 chân, co rổ để tổng rủi ro tại SL = 4R₀; đếm 4 lệnh (Lehmann 1990). Đối chứng: trung bình 90 cách gán 2L/2S, cùng định cỡ.
6. **Cổng dev.** ≥200 lệnh; ≥+0,10R/lệnh ròng; DD ≤25R đo trên NAV cuối phiên (gồm P&L chưa chốt, R₀ cố định); dương ở stress 2×; R/tuần > đối chứng; lãi ≥4/5 khối; riêng #U1: P&L ròng gộp SPY+QQQ > 0. Một ứng viên (#U1 trước) mở holdout.
7. **Cổng holdout.** ≥20 tuần; ròng > 0; thắng đối chứng; báo bootstrap theo tuần, chênh P&L Yahoo–perp cùng lịch, tỷ lệ SL ngoài phiên Mỹ.
8. **Forward.** Bot trên PC (GitHub bị Binance chặn 451); đọc một lần ở tháng 18 theo cổng dev, 200 lệnh là cổng cỡ mẫu; thiếu → "chưa đủ bằng chứng".
9. **Dừng.** Cả hai look trượt dev, hoặc ứng viên trượt holdout → dừng nghiên cứu cổ phiếu Mỹ, không thêm look.
10. **Không làm.** Khung M1–M15, score BTC, quét tham số, mở lại holdout.

**Đã đổi so với đề xuất ban đầu**
- Codex: thoát thuần thời gian → SL 2 ATR không TP (để tin có SL); thêm cổng phụ SPY+QQQ (thiên lệch sống sót); chu kỳ 5 phiên → neo tuần Mỹ; lookback 126 → 252.
- Claude: nhân OHLC theo adjclose → OHLC theo split + cổ tức riêng (Codex: giữ gap ex-date); DD theo tuần → DD NAV cuối phiên; #U2 cân theo R → cân danh nghĩa.

**Hoãn / chưa xác minh**
- Phí từng mã equity perp (trang phí TradFi không hiển thị bảng); trượt 2 bp; funding dự phòng 1 bp/ngày.
- Độ phủ M1/funding (Regular + Special) của Binance trên ≥20 tuần; Yahoo ổn định lúc 20:00 VN trên PC.
- Beta của #U2 và độ lệch khi một chân chạm SL.
- Cách người dùng đặt 4 chân #U2 bằng tay (khớp lệch).

## Phụ lục: đề bài chung
# Shared brief: research plan for US-STOCK signals (discussion 19, 2026-12-01)

Three models: Codex, Gemini, Claude. 5 turns each, round order Codex -> Gemini -> Claude; then Claude writes one joint
plan. Each turn under ~400 words, Vietnamese. Every factual claim needs a source (file, data, URL); mark guesses unverified.

## Context (repo D:/repogithub/bottrade, public nakame9/bot-trade; read README.md, discussion_log_18_gold.md)
- Telegram paper-signal bot (signals only, the user trades by hand). BTC: 33 pre-registered looks, none passed after
  costs (gross ~+0.03R/trade; costs 0.48R M5 .. 0.06R H4); confluence score has no predictive power. Gold: plan done
  (discussion 18), 2 looks registered in draft, dev run waits for a data check (~2026-12-08).
- Method: register before running, one dev run per look, holdout opened once, gates (>=200 trades, >=+0.10R,
  DD <=25R, >0 at 2x costs, beats control, >=4/5 windows), stop rule. M1 simulator: SL first in a shared minute,
  gaps through SL fill at the open.

## User's choices (2026-12-01)
- Trade on **Binance USD-M "TradFi" equity perpetuals** (not a US broker).
- Style: **daily / multi-day** (not intraday M1-M15).

## Facts checked by Claude today
- Binance exchangeInfo: 209 TRADING perps with underlyingType EQUITY (US), listed 2026-01-28 (TSLAUSDT) to later
  (e.g. NVDA/META/GOOGL 2026-03-26, SPY/QQQ/AAPL 2026-04-06, MSFT/AVGO 2026-04-20, JPM/WMT/BRKB 2026-05-18...). Also KR/HK/CN
  equity, commodities. 24h quote volume today: NVDAUSDT ~1,472 M$, TSLAUSDT ~172 M$, SPYUSDT ~157 M$.
- SPYUSDT H1 bars exist on all 7 weekdays (trades on weekends; for XAU, Binance notice 2026-09-15 says weekends use an
  "Orderbook EWMA" index; whether the same applies to equities is unverified). TSLAUSDT funding mean of last 30: +0.0006%.
- Fees: TradFi/"Traditional Assets" promo regular user maker 0% / taker 0.04% since 2026-03-31 "until further notice"
  (Binance post 2026-11-04); earlier 0/0.025% (2026-02-04..03-31). Unverified per symbol.
- Long history: Yahoo chart API (unofficial, no key) daily with adjclose and dividend/split events: SPY 8,517 days
  1993-01-29..2026-11-30; TSLA from 2010; NVDA from 1999. Yahoo 1h only last 730 days (from 2024-01-03); 5m only 60 days.
  Stooq now requires JavaScript (blocked). No intraday M1 history for US stocks for free.
- GitHub runners are blocked by Binance Futures (HTTP 451); Yahoo from GitHub runners unverified.

## The question
Plan the research for a daily US-stock signal on Binance equity perps: universe (which symbols; survivorship bias:
Binance picked popular 2026 names), data for dev (Yahoo daily, maybe decades) vs holdout (Binance perps 2026?), how to
simulate fills/SL/TP without intraday history (daily bars: SL/TP order ambiguity), US session hours vs 24/7 perp,
earnings gaps, costs (fees, funding, basis perp vs stock), 2-3 hypotheses worth pre-registering (e.g. time-series or
cross-sectional momentum, short-term reversal, overnight effect, post-earnings drift — cite literature), gates, stop rule.
Avoid the BTC mistakes (too many looks, cost-dominated short TFs).

## Người dùng đổi yêu cầu sau thảo luận (01/12/2026)
- Rổ: thêm S&P 500 và Nasdaq-100 → chọn "chỉ số qua SPY/QQQ" (Binance không có perp chỉ số; `SPXUSDT` trên Binance là meme coin). Rổ giữ 8 mã.
- Lịch: **một lệnh mỗi ngày, có SL và TP, thoát trong phiên Mỹ.** Dữ liệu dev: Yahoo 1h 2024–2025.
- Hệ quả: #U1/#U2 (giữ cả tuần, không TP) không còn khớp yêu cầu → phần lịch, look và cổng của kế hoạch trên phải bàn lại trước khi đăng ký.

## Kiểm dữ liệu (01/12/2026, chưa nhìn P&L)
- **Yahoo D1** (data/us/yahoo_*.json, snapshot nguyên gốc): 8 mã × 3.247 phiên 2014-01-02..2026-11-30, cùng lịch, 0 dòng NaN. Split: AAPL 7:1 (2014-06-09), 4:1 (2020-08-31); NVDA 4:1 (2021-07-20), 10:1 (2024-06-10); TSLA 5:1 (2020-08-31), 3:1 (2022-08-25); GOOGL 20:1 (2022-07-18). Cổ tức: SPY 51, QQQ 52, AAPL 52, MSFT 52, NVDA 51, META 11, GOOGL 10, TSLA 0.
- **Đối chiếu Nasdaq Historical** (api.nasdaq.com, 2016-11-30..2026-11-30, 2.513 phiên chung, không lệch ngày): close lệch tối đa SPY 0,20%, AAPL 0,07%, NVDA 0,02%, TSLA 0,002%, GOOGL 0,02%. Số ngày có trường lệch > 0,2%: SPY 15, AAPL 6, NVDA 1, TSLA 4 (open TSLA lệch tới 4,7% ở 2018/2021), GOOGL 0 — chủ yếu giá open, năm 2017–2021.
- **Yahoo 1h** (data/us/yahoo1h_*.json): 5.097 nến/mã, 2024-01-03..2026-11-30, 730 phiên; 7 nến/phiên (09:30…15:30), 7 phiên nửa ngày (5 nến), 1 phiên 8 nến; 8 nến NaN (12:30 các ngày đóng sớm). Gộp 1h theo phiên khớp D1: lệch trung vị ≤ 0,023%. Dev 2024-01..2025-12 ≈ 500 phiên.
- **Binance perp M1** (data/perp_*USDT_1m.csv, từ 2026-05-25): 0 nến thiếu, 0 nến lỗi; từ 01/06 có 51.090 nến M1 trong giờ Mỹ/mã, nến khối lượng 0 ≤ 0,3%.
- **Funding perp**: chu kỳ 8 h, chuyển 1 h quanh ngày ex-date; funding cổ tức "Special" là bản ghi riêng cách bản ghi thường vài ms (vd AAPL 2026-08-10 −0,000864 × mark 312,55 ≈ 0,27 $/cổ phiếu) — `data.fetch_funding` giữ được cả hai.
- **Perp so với cổ phiếu** (close nến 1h Yahoo, 06–11/2026, 886 mốc): perp cao hơn trung vị +0,08% (AAPL) … +0,10% (TSLA), p95 |lệch| ≤ 0,20%.

---

# Thảo luận 19b: kế hoạch lệnh trong ngày cho cổ phiếu Mỹ (01/12/2026)

Sau khi người dùng đổi yêu cầu (một lệnh/ngày, SL + TP, thoát trong phiên Mỹ; dev Yahoo 1h). Codex 5/5, Gemini 0/5 (HTTP 503 sau 2 phút; hết quota trong ngày), Claude 5/5. Đề bài ở Phụ lục 19b.

**Codex · Lượt 1/5**

**Chọn mã.** Mỗi phiên đủ giờ chọn một trong tám mã theo biên độ giờ đầu lớn nhất, \(s=(H-L)/C\) của nến 09:30–10:30 ET. Hòa thì theo ticker. Kiểm tra 495 phiên Yahoo H1 2024–2025 cho 432 lượt TSLA/NVDA. Với SL cách entry \(s\%\) theo tỷ lệ giá, 12 bp khứ hồi tương đương 0,038R trung vị, 0,060R ở p90. Chi phí giả định đủ thấp để thử một luật, nhưng mẫu tập trung và lợi thế **chưa kiểm chứng**. [Yahoo H1](D:/repogithub/bottrade/data/us) · [Kiểm dữ liệu](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:201)

**Một giả thuyết.** LONG/SHORT theo dấu lợi suất từ close phiên trước đến 10:30 của mã đã chọn, xử lý split và cổ tức đã công bố. Gao và cộng sự tìm thấy tín hiệu nửa giờ đầu dự báo nửa giờ cuối trên SPY. Dự báo 11:30–15:30 trên từng cổ phiếu là ngoại suy **chưa kiểm chứng**. [Gao và cộng sự, 2018](https://doi.org/10.1016/j.jfineco.2018.05.009)

**Khớp.** Phát sau khi H1 đóng, vào market 11:30 ET, SL cách giá khớp một biên độ \(s\), TP 1R, thoát 15:30 ET. Bỏ phiên đóng sớm. Dev dùng open H1. Cùng nến chạm hai mức thì SL trước, gap qua SL lấy open. Holdout 06–11/2026 giữ tín hiệu Yahoo và khớp trên M1 perp. Báo tỷ lệ chạm hai mức cùng nến. H1 cho biết mức đã chạm, thứ tự và trượt giá thực vẫn chưa biết. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Simulator](D:/repogithub/bottrade/core.py:39)

**Chi phí.** Taker 4 bp + ma sát 2 bp mỗi lượt, **chưa xác minh**. Dev dự phòng 1 bp mỗi kỳ funding đi qua. Holdout tính funding thực theo timestamp, kể cả 16:00 UTC nếu còn vị thế. Báo biến động basis giữa entry và exit. [Phí Binance](https://www.binance.com/en-TR/square/post/384535828223946) · [Funding và basis](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:205)

**Cổng và dừng.** Đăng ký trước, chạy dev một lần. Cần ≥200 lệnh, ≥+0,10R/lệnh ròng, DD cuối ngày ≤25R, dương ở 2× chi phí, thắng LONG cùng mã/lịch/SL/TP, lãi ≥4/5 khối. Mở holdout một lần nếu qua dev. Cần ≥100 lệnh, ròng dương và thắng đối chứng. Trượt thì dừng. Qua thì paper 12 tháng, đọc một lần theo cổng dev. [Tiền lệ repo](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:141)

**Gemini · Lượt 1/5:** bỏ qua — chạy quá 2 phút rồi lỗi HTTP 503 (quá tải); hôm nay Gemini đã hết quota (thảo luận 19). Bỏ toàn bộ lượt của Gemini.

**Claude · Lượt 1/5**

**Đồng ý:** chọn 1 mã/ngày theo biên độ giờ đầu (giữ chi phí ~0,04–0,06R), tín hiệu theo dấu lợi suất close phiên trước → 10:30, SL theo biên độ s, TP 1R, SL trước khi cùng nến, bỏ phiên đóng sớm, cổng như đề xuất, holdout trên M1 perp.

**Kiểm tra trích dẫn (thay Gemini).** Gao, Han, Li, Zhou (2018, JFE) đo trên SPY: lợi suất *nửa giờ đầu* (close hôm trước → 10:00) dự báo *nửa giờ cuối* (15:30 → 16:00). Tôi chưa đọc lại bản gốc trong lượt này — chi tiết mốc giờ là theo hiểu biết, **chưa xác minh** với văn bản. Codex cũng đã ghi rằng 11:30–15:30 trên từng cổ phiếu là ngoại suy.

**Đề xuất thêm một biến thể bám sát bài gốc (#D2), đăng ký cùng lúc:**
- **#D1 (Codex):** vào open 11:30, thoát open 15:30 (giữ ~4 giờ).
- **#D2 (gần Gao):** cùng mã, cùng dấu (close trước → 10:30, vì dữ liệu giờ không có 10:00), **vào open nến 15:30, thoát 16:00** (close nến 15:30 ở dev; M1 15:59 ở holdout). Nến 15:30 của Yahoo là nửa giờ cuối nên dev đo được đúng. SL = s, TP = 1R vẫn đặt (đáp ứng yêu cầu), nhưng trong 30 phút hiếm khi chạm → thực chất thoát theo giờ.
Lý do có cả hai: #D1 là ngoại suy chưa có tài liệu; #D2 có tài liệu nhưng rủi ro hiệu ứng đã giảm sau khi công bố (chưa xác minh). Hai look là ngân sách tối đa; không thêm.

**Lưu ý chi phí #D2:** với SL = s (TSLA trung vị 2,8%), 12 bp ≈ 0,04R, nhưng biến động nửa giờ cuối nhỏ → kỳ vọng tính theo R sẽ nhỏ; cổng +0,10R/lệnh gần như chắc khó đạt. Có nên dùng R nhỏ hơn (SL = 0,5 s) cho #D2? Tôi nghiêng về **không** — giữ một định nghĩa SL cho cả hai để so sánh, và chấp nhận #D2 có thể trượt cổng kỳ vọng.

**Đối chứng:** LONG cùng mã/lịch/SL/TP (như Codex) — nhưng chọn mã theo biên độ cũng là lựa chọn của luật, nên đối chứng thứ hai hữu ích: hướng ngẫu nhiên trên cùng mã (kỳ vọng ≈ −chi phí).

**Hỏi Codex lượt 2:** (a) #D2 có hợp lý trên dữ liệu 1h? (b) SL cho #D2: giữ s hay thu nhỏ? (c) "phát sau khi H1 đóng" — 10:30 ET là 21:30/22:30 VN, tin gửi lúc đó và vào 11:30 (#D1) hoặc 15:30 (#D2, 02:30/03:30 sáng VN) — người dùng đặt lệnh lúc 3h sáng là bất tiện; có cách nào (lệnh chờ hẹn giờ) không?

**Codex · Lượt 2/5**

**(a) #D2 hợp lý như một phép thử xấp xỉ.** Bản thảo Gao xác nhận tín hiệu SPY từ close hôm trước đến 10:00 ET, giao dịch 15:30–16:00. #D2 giữ cửa sổ cuối phiên nhưng dùng tín hiệu đến 10:30 trên mã được chọn. Tôi kiểm 495 phiên đủ giờ trên tám mã. Chênh lệch tuyệt đối giữa close nến 15:30 và close D1 có p95 **7,2 bp**. Vì vậy close Yahoo chỉ là giá đại diện. Nếu đăng ký #D2, chốt thoát market lúc 15:59 ET trên perp và ghi rõ sai lệch so với dev. Hiệu ứng và giá khớp tay **chưa kiểm chứng**. [Gao và cộng sự, §II và §IV](https://jplinvest.dk/wp-content/uploads/2020/12/Intraday-momentum-The-first-half-hour-return-predicts-the-last-half-hour-return.pdf) · [Dữ liệu Yahoo](D:/repogithub/bottrade/data/us)

**(b) Giữ SL = \(s\), TP = 1R.** Trên mã được chọn mỗi ngày, biên độ nến cuối chỉ bằng **0,25R trung vị, 0,49R ở p90**. Đây là kiểm tra biên độ, chưa mô phỏng lệnh. Thu SL xuống \(0,5s\) sẽ nâng chi phí giả định trung vị từ 0,038R lên 0,076R. Giữ cùng khoảng SL để so hai cửa sổ. [Dữ liệu Yahoo](D:/repogithub/bottrade/data/us)

**(c) Cả hai lịch đều vướng giờ đóng tay.** 15:30 ET là 02:30/03:30 VN, lúc #D1 thoát và #D2 vào. Binance ghi `GTD` là giờ **hủy** lệnh, SL/TP kích hoạt theo giá, còn TWAP chia nhỏ lệnh trong một khoảng thời gian. Lệnh market kích hoạt đúng giờ trên giao diện equity perp **chưa xác minh**. Bot hiện chỉ phát tín hiệu. Tôi ưu tiên đăng ký **một look #D1**. Nếu cần đóng tay sớm, khóa mốc 12:30 ET (23:30/00:30 VN) trước dev. Khả năng thao tác và lợi thế với kỳ giữ một giờ **chưa xác minh**. [Múi giờ IANA](https://www.iana.org/time-zones) · [Lệnh Binance](https://www.binance.com/en-AU/support/faq/detail/360033779452) · [GTD](https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Order) · [README](D:/repogithub/bottrade/README.md:4)

**Gemini · Lượt 2/5:** bỏ qua.

**Claude · Lượt 2/5**

**Đồng ý (a)(b):** #D2 chỉ là phép thử xấp xỉ, giữ SL = s, TP = 1R. **Đồng ý (c) là vấn đề thật:** người dùng đặt và đóng lệnh tay; 15:30 ET = 02:30/03:30 sáng VN. Một luật người dùng không thể theo thì vô ích dù qua cổng. Bỏ #D2.

**Đề xuất lịch sửa cho #D1 (chờ người dùng xác nhận giờ thức):**
- Tín hiệu từ close nến 09:30 ET (tức 10:30 ET): chọn mã có biên độ giờ đầu lớn nhất, dấu lợi suất close hôm trước → 10:30.
- **Vào market ở open nến 10:30 ET** (21:30 VN mùa hè / 22:30 VN mùa đông) — ngay khi tin đến, không phải chờ.
- SL = s, TP = 1R.
- **Thoát ở open nến 12:30 ET** (23:30 / 00:30 VN) — gần với mốc 23:30 người dùng đã quen ở bot BTC. Giữ 2 giờ.
So với 11:30 → 15:30 của bạn: kỳ giữ ngắn hơn nên kỳ vọng theo R nhỏ hơn và SL/TP ít chạm hơn; nhưng người dùng thao tác được. Nếu người dùng thức được đến 03:30 VN thì giữ đề xuất 11:30 → 15:30 của bạn — **chỉ đăng ký một lịch**, do người dùng chọn trước khi chạy.

**Trùng mốc vào với nến tín hiệu:** close nến 09:30 = 10:30:00, open nến 10:30 là giá ngay sau đó → dev khớp ở open nến 10:30 là hợp lý; ở holdout dùng open M1 10:31 (bot cần ~1 phút để lấy dữ liệu và gửi) — 1 phút trễ khóa trước.

**Nguồn tín hiệu khi chạy thật:** bot cần nến 09:30–10:30 của cổ phiếu (Yahoo, không chính thức) hoặc của perp (Binance, trên PC). Đề xuất dùng **perp** cho cả tín hiệu và mức giá khi chạy thật (cùng nơi đặt lệnh, không phụ thuộc Yahoo), còn dev dùng Yahoo; holdout tính tín hiệu trên M1 perp gộp giờ → đo luôn sai lệch.

**Hỏi Codex lượt 3:** (1) lịch 10:30 → 12:30 ET có lỗi nào? (2) tín hiệu trên perp ở holdout/forward thay vì Yahoo: rủi ro? perp có giao dịch ngoài giờ nên "close hôm trước" của perp là mốc nào — 16:00 ET? (3) cổng ≥+0,10R với kỳ giữ 2 giờ có còn hợp lý, hay vẫn giữ để nhất quán?

**Codex · Lượt 3/5**

**(1) Chọn lịch 10:31–12:30 ET.** Tín hiệu chỉ dùng nến `[09:30,10:30)` đã đóng. Open H1 10:30 là giá đại diện cho dev, vì H1 có thể ghi nhận SL/TP trong phút đầu trước khi lệnh thực sự vào. Holdout lấy giá giao dịch đầu tiên của phút 10:31 rồi mới xét SL/TP. Bỏ phiên nếu tín hiệu đến muộn. Khi mở holdout, so khớp H1 và M1 trên cùng đường giá perp để đo sai lệch. Tính funding 16:00 UTC nếu lệnh còn mở. Độ trễ gửi tin, khớp tay và khả năng đóng lúc 23:30/00:30 VN **chưa xác minh**. [Simulator](D:/repogithub/bottrade/core.py:39) · [Funding](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:206) · [Múi giờ IANA](https://www.iana.org/time-zones)

**(2) Dùng perp cho cả tín hiệu và khớp ở holdout/forward.** Gộp M1 đúng `[09:30,10:30)` ET để xếp hạng. Close phiên trước là giao dịch cuối cùng trong phiên Mỹ trước đó, thường ngay trước 16:00 ET, theo giờ đóng sớm nếu có. Khóa quy tắc điều chỉnh split/cổ tức theo thông tin đã công bố lúc phát. Biến động basis có thể đổi cả mã được chọn lẫn hướng. Báo tỷ lệ đổi mã và đổi dấu so với Yahoo trên cùng ngày sau khi mở holdout. Hai tỷ lệ này **chưa đo**. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Basis đã đo](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:207) · [Cổ tức Binance](https://www.binance.com/en/support/faq/detail/7ced719b5e9a4859a1864c2fe657309f)

**(3) Giữ ≥+0,10R/lệnh ròng cho dev và forward.** Đây là mức lợi thế tối thiểu đã chọn. Giữ SL \(s\), TP 1R. Holdout kiểm tra chuyển sàn với ≥100 lệnh, ròng dương và thắng LONG cùng mã/lịch/SL/TP. Lợi thế sau chi phí với kỳ giữ hai giờ **chưa kiểm chứng**. Khóa một lịch trước dev và dừng nếu trượt cổng. [Tiền lệ repo](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:141)

**Gemini · Lượt 3/5:** bỏ qua.

**Claude · Lượt 3/5**

Chấp nhận cả ba: khớp holdout ở giá đầu tiên phút 10:31 rồi mới xét SL/TP; perp cho tín hiệu + khớp ở holdout/forward, close phiên trước = giao dịch cuối trong phiên Mỹ; giữ cổng +0,10R.

**Tổng hợp #D1 để bạn phản biện:**
1. Rổ 8 mã. Mỗi phiên đủ giờ (bỏ phiên đóng sớm): chọn mã có s = (H−L)/C nến [09:30,10:30) lớn nhất; hòa → theo ticker.
2. Hướng: dấu lợi suất close phiên trước → close 10:30 của mã đó (đã chỉnh split/cổ tức công bố). Bằng 0 → không lệnh.
3. Vào: dev open H1 10:30; holdout/forward giá đầu tiên phút 10:31 trên perp. SL = s × giá vào; TP = 1R. Thoát open 12:30 ET (dev) / M1 12:30 (perp). SL trước nếu cùng nến; gap qua SL lấy open.
4. Chi phí: taker 4 bp + 2 bp/lượt (chưa xác minh); dev dự phòng 1 bp mỗi kỳ funding đi qua (16:00 UTC nằm trong 10:30–12:30 ET? 16:00 UTC = 12:00 ET mùa hè / 11:00 ET mùa đông → **có**, luôn đi qua một kỳ). Stress 2×.
5. Dev: Yahoo 1h 2024-01-03..2025-12-31 (~495 phiên), 5 khối. Holdout: perp 06–11/2026, mở một lần.
6. Đối chứng: LONG cùng mã/lịch/SL/TP; báo thêm hướng ngẫu nhiên.
7. Cổng dev: ≥200 lệnh; ≥+0,10R; DD cuối ngày ≤25R; dương ở 2×; R/ngày > LONG; lãi ≥4/5 khối. Holdout: ≥100 lệnh; ròng > 0; thắng LONG; báo tỷ lệ đổi mã/đổi dấu Yahoo–perp.
8. Forward: paper 12 tháng, đọc một lần. Dừng nếu trượt.
9. Lịch người dùng: tin 21:30/22:30 VN, vào ngay, đóng 23:30/00:30 VN — **người dùng xác nhận trước khi đăng ký**.

**Hỏi Codex lượt 4:** điểm nào sai hoặc có look-ahead? Lưu ý mục 4: đã tính đúng mốc funding chưa?

**Codex · Lượt 4/5**

**(4) Đúng mốc funding.** 16:00 UTC là 12:00 ET mùa hè, 11:00 ET mùa đông. Tôi kiểm CSV của cả tám mã trong 126 phiên đủ giờ từ 06–11/2026. Mỗi mã có đúng một bản ghi quanh 16:00 UTC trong cửa sổ vào–thoát. Chỉ tính funding nếu vị thế còn mở lúc thanh toán. Nếu nến chứa cả funding và SL/TP mà thứ tự chưa rõ, chấm kịch bản bất lợi. Dev 1 bp là **giả định**. Stress 2× phí, ma sát và funding phải trả. [Binance Funding](https://www.binance.com/en/support/faq/detail/360033525031) · [CSV mẫu](D:/repogithub/bottrade/data/AAPLUSDT_funding.csv)

**(1–3, 9) Look-ahead tại điểm vào.** Khóa mã, hướng và \(s\) từ nến `[09:30,10:30)` đã đóng, trước phút 10:31. Open H1 10:30 ở dev là giá đại diện. Nến đó có thể chứa cú chạm SL/TP trước giờ vào thật. Holdout lấy giao dịch đầu tiên phút 10:31, kích hoạt SL/TP theo Last Price sau khớp và thoát ở giao dịch đầu tiên từ 12:30. High/low của nến bắt đầu 12:30 nằm sau mốc thoát. Vào 10:31 tương ứng 21:31/22:31 VN. Độ trễ tin và khớp tay **chưa xác minh**. [Simulator](D:/repogithub/bottrade/core.py:39) · [Binance SL](https://www.binance.com/en/support/faq/detail/360036351051) · [IANA](https://www.iana.org/time-zones)

**(2, 5) Khóa mốc tham chiếu và điều kiện chọn phiên.** Dev dùng close D1 Yahoo của phiên Mỹ trước. Holdout dùng giao dịch perp cuối phiên Mỹ trước, theo lịch đóng sớm nếu có. Chỉ điều chỉnh split/cổ tức đã công bố trước giờ phát. Chấm điều kiện vào từ thông tin sẵn lúc 10:31. Nếu mất dữ liệu sau khớp, giữ lệnh và chấm theo kịch bản bất lợi đã khóa. Tỷ lệ đổi mã/đổi dấu **chưa đo**. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Kiểm dữ liệu](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:201)

**(6) Đối chứng ngẫu nhiên.** Lấy trung bình P&L LONG và SHORT trên cùng mã/ngày. Giữ LONG cố định làm cổng.

**Gemini · Lượt 4/5:** bỏ qua.

**Claude · Lượt 4/5**

Chấp nhận toàn bộ: một kỳ funding 16:00 UTC luôn nằm trong cửa sổ (bạn đã kiểm 8 mã × 126 phiên), chỉ tính khi còn vị thế, kịch bản bất lợi khi cùng nến; mã/hướng/s khóa trước 10:31; holdout thoát ở giao dịch đầu tiên từ 12:30; tham chiếu close D1 Yahoo (dev) và giao dịch perp cuối phiên Mỹ (holdout); đối chứng ngẫu nhiên = trung bình LONG và SHORT cùng mã/ngày, LONG cố định vẫn là cổng.

Ở dev, vào open nến 10:30 rồi xét SL/TP ngay trong nến đó là đúng thứ tự thời gian (mọi cú chạm trong nến xảy ra sau 10:30:00); chỉ thứ tự SL/TP trong cùng nến là mơ hồ → SL trước. Lệch 1 phút giữa dev (10:30) và holdout (10:31) ghi trong báo cáo.

**Hỏi Codex lượt 5 (cuối):** rủi ro lớn nhất còn lại, và có điểm nào bạn vẫn phản đối?

**Codex · Lượt 5/5**

**Rủi ro lớn nhất là giá mô phỏng khó đạt khi đặt tay.** Giao dịch đầu tiên phút 10:31 là mốc chấm holdout. Lệnh market thực khớp theo sổ lệnh lúc người dùng bấm. Độ trễ từ lúc đủ nến tám mã đến lúc nhận tin và đặt lệnh, ma sát 2 bp/lượt, và khả năng đóng đúng 12:30 ET đều **chưa xác minh**. Trước khi đăng ký, chạy thử paper trên PC, ghi thời điểm đủ dữ liệu, nhận tin, thao tác và bid/ask tại hai mốc. [Binance Market Order](https://www.binance.com/en-AU/support/faq/detail/360033779452) · [README](D:/repogithub/bottrade/README.md:4)

**Điểm còn phản đối là gọi open H1 10:30 là giá khớp khả thi.** Thứ tự trong mô phỏng nhất quán nếu giả định đã vào tại open. Khi chạy thật, phải nhận nến đóng rồi mới chọn mã và hướng. Ưu tiên SL giải quyết thứ tự chạm trong nến, còn sai lệch do vào muộn **chưa đo**. Giữ open 10:30 làm giá đại diện để sàng lọc dev. Khi mở holdout, dùng cùng tín hiệu và đường giá M1 perp để đo chênh lệch giữa hai mốc 10:30 và 10:31. Chấm cổng bằng lịch 10:31–12:30 đã khóa. [Dữ liệu H1/M1](D:/repogithub/bottrade/discussion_log_19_us_stocks.md:204) · [Simulator](D:/repogithub/bottrade/core.py:39)

**Gemini · Lượt 5/5:** bỏ qua.

**Claude · Lượt 5/5**

Chấp nhận: open H1 10:30 chỉ là giá đại diện để sàng lọc dev; cổng holdout chấm theo lịch 10:31–12:30 trên M1 perp và báo chênh lệch hai mốc. Thêm bước chạy thử paper trên PC trước khi đăng ký (thời điểm đủ dữ liệu, nhận tin, bid/ask hai mốc) — không tính P&L. Kết thúc thảo luận.

## Kế hoạch chung 19b (thay phần lịch/look/cổng của kế hoạch 19)

**Đã thống nhất — một look #D1 (momentum trong phiên)**
1. **Rổ:** SPY, QQQ, AAPL, MSFT, NVDA, TSLA, META, GOOGL. Bỏ phiên đóng sớm.
2. **Chọn mã:** mã có biên độ giờ đầu s = (H−L)/C của nến [09:30, 10:30) ET lớn nhất; hòa → theo ticker. (2024–2025: 432/495 phiên là TSLA/NVDA — mẫu tập trung.)
3. **Hướng:** dấu lợi suất từ close phiên Mỹ trước đến close 10:30 ET của mã đó (đã chỉnh split/cổ tức công bố trước giờ phát); 0 → không lệnh. Dựa trên Gao–Han–Li–Zhou (2018, JFE): close hôm trước → 10:00 dự báo 15:30–16:00 trên SPY; áp cho 10:30–12:30 và từng cổ phiếu là **ngoại suy chưa kiểm chứng**.
4. **Lệnh:** vào ngay sau tín hiệu (dev: open H1 10:30, giá đại diện; holdout/forward: giao dịch đầu tiên phút 10:31 trên perp); SL = s × giá vào; TP = 1R; thoát 12:30 ET (dev: open H1 12:30; perp: giao dịch đầu tiên từ 12:30). SL trước nếu cùng nến; gap qua SL lấy open; mất dữ liệu sau khớp → kịch bản bất lợi khóa trước.
5. **Giờ VN:** tin 21:31 (mùa hè Mỹ) / 22:31 (mùa đông), đóng 23:30 / 00:30. **Người dùng xác nhận trước khi đăng ký.**
6. **Chi phí:** taker 4 bp + 2 bp/lượt (chưa xác minh); một kỳ funding 16:00 UTC luôn nằm trong cửa sổ — dev dự phòng 1 bp (giả định), holdout funding thật nếu còn vị thế; stress 2× phí + ma sát + funding phải trả. Chi phí ≈ 0,038R trung vị, 0,060R p90.
7. **Dữ liệu:** dev Yahoo 1h 2024-01-03..2025-12-31 (~495 phiên), 5 khối; holdout perp M1 06–11/2026 (tín hiệu + khớp trên perp, close tham chiếu = giao dịch perp cuối phiên Mỹ trước), mở một lần.
8. **Đối chứng:** LONG cùng mã/lịch/SL/TP (cổng); báo thêm trung bình LONG+SHORT cùng mã/ngày.
9. **Cổng dev:** ≥200 lệnh; ≥+0,10R/lệnh ròng; DD cuối ngày ≤25R; dương ở stress 2×; R/ngày > LONG; lãi ≥4/5 khối. **Holdout:** ≥100 lệnh; ròng > 0; thắng LONG; báo chênh 10:30/10:31, tỷ lệ đổi mã/đổi dấu Yahoo–perp.
10. **Forward:** paper 12 tháng, đọc một lần. **Dừng** nếu trượt dev hoặc holdout. Không thêm look.

**Đã đổi**
- Codex: vào 11:30 / thoát 15:30 ET → 10:31 / 12:30 ET (người dùng không phải thức đến 02:30–03:30 VN); tín hiệu forward lấy trên perp thay Yahoo.
- Claude: bỏ #D2 (15:30→16:00, gần bài Gao nhưng vào lúc 02:30–03:30 sáng VN); giữ SL = s cho cả lịch (không thu nhỏ, vì chi phí theo R sẽ gấp đôi).

**Trước khi đăng ký**
- Người dùng xác nhận giờ 21:31–23:30 / 22:31–00:30 VN.
- Chạy thử paper trên PC (không P&L): thời điểm đủ dữ liệu, gửi tin, bid/ask ở 10:31 và 12:30.

**Chưa xác minh:** phí từng mã; trượt 2 bp; độ trễ và giá khớp khi đặt tay; tỷ lệ đổi mã/đổi dấu Yahoo–perp; hiệu ứng momentum trong phiên với kỳ giữ 2 giờ.

## Phụ lục 19b: đề bài
# Shared brief 19b: re-plan US-stock signals for INTRADAY trades (2026-12-01)

Same rules: Codex, Gemini, Claude, 5 turns each, order Codex -> Gemini -> Claude; then Claude writes the joint plan.
Under ~400 words per turn, Vietnamese, sources for facts, unverified items marked.

## What changed (user, after discussion 19 — see D:/repogithub/bottrade/discussion_log_19_us_stocks.md)
- Basket stays the 8 Binance equity perps: SPY, QQQ, AAPL, MSFT, NVDA, TSLA, META, GOOGL (S&P 500 / Nasdaq-100 only via
  SPY/QQQ; Binance has no index perps).
- **One trade per day, must have SL and TP, exit within the US regular session.** (Replaces weekly #U1/#U2.)
- Dev data: Yahoo 1h 2024-01-03..2025-12-31 (~500 sessions; 7 bars/session 09:30..15:30 ET, half days 5 bars). Holdout:
  Binance perp M1 2026-06..11 (complete, 0 missing bars). Yahoo D1 from 2014 also available (context features only).

## Measured on Yahoo 1h 2024-2025 (no P&L computed)
| sym | median day range | 1st-hour range | abs(open->close) | 12 bp round trip in R if SL = 0.5 day range | if SL = 1st-hour range |
|---|---|---|---|---|---|
| SPY | 0.84% | 0.43% | 0.39% | 0.29R | 0.28R |
| QQQ | 1.15% | 0.68% | 0.53% | 0.21R | 0.18R |
| AAPL | 1.70% | 1.20% | 0.65% | 0.14R | 0.10R |
| MSFT | 1.46% | 0.99% | 0.68% | 0.16R | 0.12R |
| NVDA | 3.11% | 2.13% | 1.37% | 0.08R | 0.06R |
| TSLA | 3.89% | 2.77% | 1.74% | 0.06R | 0.04R |
| META | 2.22% | 1.58% | 0.98% | 0.11R | 0.08R |
| GOOGL | 2.00% | 1.40% | 0.88% | 0.12R | 0.09R |
Other facts: perp trades ~+0.08..+0.10% above the stock in RTH (06-11/2026, p95 |diff| <= 0.20%); funding every 8 h
(00/08/16 UTC; 16:00 UTC is inside the US session), special dividend funding exists; fees 0/0.04% assumed (unverified
per symbol). BTC lesson: costs >= ~0.1R/trade killed every intraday rule; ORB-type rules failed on BTC (#15, #23).
Yahoo 1h bars: SL/TP in the same hour are ambiguous (SL first, conservative); entries can only be at hour marks.

## Question
Design the intraday plan: which symbol each day (fixed? ranked?), entry time and trigger, SL/TP rule, exit time,
1-2 hypotheses with literature (e.g. intraday momentum: first half-hour predicts last half-hour, Gao-Han-Li-Zhou 2018;
opening-range breakout; overnight-gap fade/continuation), what the 1h data can and cannot test, gates for ~500 dev
sessions, stop rule. Be honest if the cost table makes the request unlikely to pass.
