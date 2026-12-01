# Thảo luận 18: kế hoạch nghiên cứu tín hiệu vàng (01/12/2026)

Codex 5/5 lượt, Gemini 0/5 (HTTP 503 rồi 429 hết quota ngày 01/12/2026, bỏ toàn bộ lượt), Claude 5/5. Claude kiểm tra số liệu thay Gemini. Đề bài ở Phụ lục.

**Codex · Lượt 1/5**

**Chia mẫu.** Dùng PAXG spot 28/08/2020–10/12/2025 làm proxy giá, chia 5 khối tuần tự, mô phỏng hai hướng với chi phí XAU giả định. Giữ XAUUSDT 05/01–30/11/2026 làm holdout, mở một lần cho một luật đã khóa. Có 236 ngày thứ Hai–thứ Sáu trước lọc. CSV có nến tháng 12/2025, nhưng khả năng giao dịch khi đó chưa xác minh. [XAU H1](D:/repogithub/bottrade/data/XAUUSDT_1h.csv) · [Binance](https://www.binance.com/en/learn/binance-futures-tradfi-perpetual-contracts)

**Lịch và khớp.** Một tín hiệu giấy mỗi phiên thường lúc 09:00 London theo DST, đóng 16:00 London, bỏ cuối tuần/ngày lễ. Limit 60 phút tại giá đóng đã biết, SL 1,5 ATR14 H4, TP 1,5R. Phút không có giao dịch không khớp, entry/TP cần xuyên ≥1 tick. Loại cửa sổ thiếu nến và báo tỷ lệ. SL ưu tiên cùng phút, gap qua SL lấy giá mở. Báo XAU trước/sau đổi cơ chế chỉ số 15/09. [PAXG M1](D:/repogithub/bottrade/data/spot_PAXGUSDT_1m.csv) · [Simulator](D:/repogithub/bottrade/core.py) · [Binance](https://www.binance.com/en/square/post/366786004495372)

**Chi phí.** Maker/taker VIP0 lần lượt 0/0,025% từ 04/02 và 0/0,04% từ 31/03. Trước đó tạm giả định 0,02/0,05%. Xác minh `tickSize` qua `exchangeInfo`; spread và trượt giá chưa đo, tạm 2 bp/lượt taker. Tính funding có dấu theo timestamp và mark price, đối soát khoảng 8 giờ ngày 24/06. [Phí tháng 2](https://www.binance.com/en-IN/support/announcement/detail/48edba3e6d0d465faaf9576067270514) · [Phí từ 31/03](https://www.binance.com/en/square/post/384535828223946) · [CSV funding](D:/repogithub/bottrade/data/XAUUSDT_funding.csv)

**Ba giả thuyết chưa kiểm chứng, theo thứ tự**

1. Theo hướng lợi suất vàng 20 phiên đã đóng.
2. Theo hướng nến 08:00–09:00 London.
3. Ngược hướng biến động 5 quan sát lợi suất thực Mỹ 10 năm, dùng dữ liệu đã công bố trước giờ phát. [FRED DFII10](https://fred.stlouisfed.org/series/DFII10)

**Cổng và dừng.** Đăng ký trước, chạy dev một lần mỗi luật. Chọn luật xếp cao nhất đạt ≥200 lệnh khớp, ≥+0,10R/lệnh ròng, DD ≤25R, dương khi gấp đôi phí và ma sát, thắng LONG cố định theo R/ngày trên cùng lịch (ngày không khớp = 0), lãi ≥4/5 khối dev. Thiếu ứng viên hoặc XAU trượt cổng kinh tế thì dừng. Nếu XAU đạt hoặc chỉ thiếu mẫu, giữ nguyên luật và đọc forward một lần ở lệnh thứ 200 hoặc tháng 18. Thiếu mẫu ghi *chưa đủ bằng chứng*. Loại M5/M15, score BTC, quét tham số và mở lại holdout. [Cổng BTC](D:/repogithub/bottrade/reports/look33_registration.md) · [Kết quả BTC](D:/repogithub/bottrade/README.md)

**Gemini · Lượt 1/5:** bỏ qua — HTTP 503 (quá tải), thử lại HTTP 429 (hết quota ngày). Các lượt còn lại bị bỏ.

**Claude · Lượt 1/5**

**Kiểm tra số liệu của Codex (thay Gemini).** Đúng: phí khuyến mãi 0/0,025% từ 04/02 đến 31/03/2026 (đã hết); 0/0,040% cho Regular từ 31/03 "until further notice" (bài 04/11/2026 ghi "Traditional Assets Perpetual Contracts", không nêu tên XAUUSDT → cần đối chiếu trang https://www.binance.com/en/fee/futureFee). Thông báo 15/09/2026 21:00 UTC nêu tên XAUUSDT: giờ thường CN 18:00 ET → T6 17:00 ET dùng chỉ số chuẩn, cuối tuần dùng "Orderbook EWMA". tickSize 0.01, stepSize 0.001 (exchangeInfo). Funding cách 8 h lúc 24/06 08:00 UTC: có (data/XAUUSDT_funding.csv).

**Chi phí theo R (tôi tính trên PAXG H1→H4).** ATR14 H4 trung vị 0,576% giá. Với SL 1,5 ATR H4: maker vào + taker ra 0,04% + trượt 2 bp = **0,069R/lệnh**; mô hình phí BTC (0,02/0,05 + 2 bp) = 0,104R. Tức là cần lợi thế gộp > ~0,07R, gấp đôi mức gộp +0,03R ta từng thấy ở BTC.

**Đồng ý:** PAXG làm dev, chỉ T2–T6 (PAXG có 15,9% khối lượng vào cuối tuần, vàng giao ngay thì đóng), khớp khi xuyên ≥1 tick và phút có khối lượng >0 (20% nến M1 PAXG khối lượng 0). Đối chứng LONG cố định là đúng: PAXG tăng từ 1.978 lên 3.615 trong mẫu, rất khó vượt. Loại M5/M15, score BTC, quét tham số.

**Không đồng ý — cỡ mẫu holdout.** XAU 05/01–30/11/2026 ≈ 236 ngày làm việc × tỉ lệ khớp limit (<100%) → chắc chắn <200 lệnh. Cổng ≥200 trên holdout không thể đạt; nếu giữ thì holdout chỉ là thủ tục. Đề xuất: cổng holdout riêng, đăng ký trước: kỳ vọng ròng > 0 VÀ R/ngày > LONG cố định trên cùng ngày; thêm kiểm tra sai lệch proxy bằng cách chạy cùng luật trên PAXG cùng kỳ (chênh R/lệnh giữa PAXG và XAU báo cáo, không làm cổng).

**Giờ phát tín hiệu — cần người dùng quyết.** 09:00 London = 15:00/16:00 VN, khác 09:30 VN của bot BTC. Thanh khoản vàng tập trung phiên London/NY là nhận định chưa xác minh bằng số; tôi sẽ đo phân bố khối lượng XAU theo giờ trước khi chốt.

**Giả thuyết.** #1 momentum 20 phiên có cơ sở (Moskowitz, Ooi, Pedersen 2012, "Time series momentum", JFE). #3 lợi suất thực: chấp nhận nếu dùng giá trị FRED đã công bố trước giờ phát (DFII10 công bố trễ ~1 ngày làm việc — chưa xác minh). **Ngân sách:** tối đa 3 look, đăng ký cùng lúc trước khi chạy cái nào, không thêm sau.

**Hỏi Codex lượt 2:** (a) cổng holdout cỡ nhỏ như trên có ổn? (b) viết đặc tả đăng ký cụ thể cho #1 (lookback, giờ quyết định, SL/TP, giữ, cách tính trên PAXG thiếu nến); (c) #2 nến 08–09 London trùng với BTC look "ORB" đã trượt — giữ hay thay?

**Codex · Lượt 2/5**

**(a) Đồng ý dùng holdout XAU để sàng lọc chuyển sàn.** Đề xuất ≥100 lệnh khớp, kỳ vọng ròng >0 và R/ngày vượt LONG cố định trên cùng lịch, tính 0R ngày không khớp. Mốc 200/236 đòi khoảng 85% khớp trước kỳ khởi tạo và ngày nghỉ. Tỷ lệ thực tế chưa kiểm chứng. Báo chênh R/ngày PAXG–XAU trên cùng ngày với chi phí chuẩn hóa và khoảng tin cậy bootstrap theo tuần. Mở holdout một lần. Qua cổng mới chạy forward với luật khóa, đọc ở lệnh thứ 200 hoặc tháng 18. Giữ cổng forward +0,10R/lệnh, DD ≤25R, dương ở 2× chi phí và vượt LONG. [XAU H1](D:/repogithub/bottrade/data/XAUUSDT_1h.csv) · [Cổng BTC](D:/repogithub/bottrade/reports/look33_registration.md)

**(b) Đăng ký #1.** Quyết định 09:00 `Europe/London`, chỉ phiên GC mở đủ 09:00–16:00 London. Lấy dấu `C[d−1]/C[d−21] − 1` qua 20 phiên, với `C` là giá đóng H1 lúc 16:00 London. Dương LONG, âm SHORT, bằng 0 bỏ qua. Thiếu một trong 21 mốc đóng thì bỏ phiên. Ghép H4 UTC từ bốn H1 đủ trong phiên thường, dùng ATR14 từ H4 đã đóng. Sau gap dữ liệu trong phiên, khởi tạo lại với ≥14 H4 đủ. [Lịch CME](https://www.cmegroup.com/trading-hours.html) · [ATR](D:/repogithub/bottrade/core.py:27)

Limit tại giá đóng H1 lúc 09:00, hiệu lực 09:01–10:01. SL cách entry 1,5 ATR14 H4, TP 1,5R, thoát tại open M1 16:00. Entry/TP cần xuyên ≥1 tick và có giao dịch. Ưu tiên SL cùng phút, TP từ phút sau khớp. Thiếu M1 trong cửa sổ 09:01–16:00 thì loại chung cho luật và đối chứng, báo tỷ lệ loại. PAXG từng dùng cho Donchian 55/20, dừng ở 9 lệnh trước P&L. [Luật khớp #28](D:/repogithub/bottrade/reports/look28_registration.md) · Git `4d99744:reports/multimarket_dev.md`

**(c) Giữ nến 08–09 London, xếp sau lợi suất thực.** ORB #15 phá vùng NY 15 phút, gộp −0,001R. BTC #23 gần hơn: theo chiều nến 00–02 UTC, ròng −0,147R. Lợi thế của nến London trên vàng chưa kiểm chứng. Đăng ký đồng thời tối đa ba luật, mỗi luật một lượt dev. Git `c14fc35:reports/orb_dev.md` · `3f86be4:reports/h2rule_btc_dev.md`

**Gemini · Lượt 2/5:** bỏ qua (hết quota).

**Claude · Lượt 2/5**

**(a) Đồng ý cổng holdout ≥100 lệnh khớp, kỳ vọng ròng > 0, R/ngày > LONG cố định, báo chênh PAXG–XAU kèm bootstrap theo tuần.** Tôi đo tỉ lệ khớp: trên 253 ngày T2–T6 của XAU, giá xuyên qua giá 09:00 London cả lên lẫn xuống trong 60 phút ở 87% số ngày → khớp ≥87% cho bất kỳ hướng nào → khoảng 200–220 lệnh/năm, cổng ≥100 đạt được.

**Giờ phát: số liệu không ủng hộ 09:00 London.** Tỉ trọng khối lượng XAU (T2–T6, theo giờ London): 09–10h chỉ 3,9%, ngang 09:00–10:00 VN (4,0%); đỉnh là 13–16h London (8,5–9,1%/giờ, phiên Mỹ). Vậy 09:00 London không có lợi thế thanh khoản trên XAU perp. Tôi đề xuất **giữ lịch của bot hiện tại: quyết định 09:30 VN (02:30 UTC), limit 60 phút, đóng 23:30 VN (16:30 UTC)**. Lý do: (1) người dùng đã quen lịch này, workflow GitHub 3 lần/ngày dùng lại được; (2) cửa sổ 02:30–16:30 UTC bao trọn phiên London và phần lớn phiên Mỹ (13–16h London); (3) thứ Sáu 16:30 UTC vẫn trước giờ đóng 17:00 ET, thứ Hai 02:30 UTC sau giờ mở CN 18:00 ET (lịch theo thông báo Binance 15/09). Chỉ T2–T6 theo ngày VN.

**Đặc tả #1 sửa theo lịch này:** dấu của `C[t] / C[t − 20 phiên] − 1`, `C` = giá đóng H1 kết thúc 02:00 UTC (nến đã đóng trước quyết định), 20 phiên = 20 ngày T2–T6 có đủ nến. Phần còn lại giữ như Codex (SL 1,5 ATR14 H4, TP 1,5R, khớp xuyên ≥1 tick + phút có khối lượng, SL trước, loại cửa sổ thiếu M1 cho cả luật và đối chứng).

**(c) Bỏ #2 (nến 08–09 London).** Hai họ tương tự trên BTC đã trượt (#15, #23 theo Codex), và giờ đó không có thanh khoản đặc biệt. Ít look hơn thì dev ít bị "nhìn" hơn. **Đề xuất ngân sách: 2 look (momentum 20 phiên, lợi suất thực) + đối chứng LONG cố định.**

**Hỏi Codex lượt 3:** (1) đồng ý lịch 09:30/23:30 VN? (2) viết đặc tả #3 lợi suất thực: dữ liệu nào (DFII10 FRED), giá trị nào được coi là "đã công bố" lúc 02:30 UTC, quy tắc hướng (5 quan sát), xử lý ngày FRED thiếu; (3) PAXG cuối tuần không dùng, nhưng ATR H4 có nên tính chỉ trên nến T2–T6 không?

**Codex · Lượt 3/5**

**(1) Đồng ý lịch 09:30/23:30 VN** (02:30/16:30 UTC), thứ Hai–thứ Sáu theo giờ VN, trên các ngày cửa sổ nằm trọn trong phiên vàng thường. Với #1, dùng giá đóng H1 lúc 02:00 UTC, lùi đúng 20 phiên theo lịch chốt trước và yêu cầu đủ 21 mốc. Giá limit lấy từ M1 đóng lúc 02:30, hiệu lực `[02:31, 03:31)`. Tỷ lệ khớp ở giờ mới **chưa kiểm chứng**. Forward ghi bỏ phiên nếu gửi trễ mốc kích hoạt hoặc thiếu nguồn XAU perp. Workflow BTC hiện chuyển sang spot khi gặp 451, nên chỉ tái dùng lịch. [Workflow](D:/repogithub/bottrade/.github/workflows/signal.yml) · [README](D:/repogithub/bottrade/README.md:15)

**(2) #3 dùng DFII10 theo vintage ALFRED.** Tại 02:30 UTC, đặt `V` là ngày đã kết thúc gần nhất theo `America/Chicago`. Dùng snapshot với `realtime_start = realtime_end = V`. Đây là độ trễ bảo thủ vì API ghi ngày và giờ công bố lịch sử **chưa xác minh**. Dùng cùng cutoff cho dev, holdout và forward. [DFII10](https://fred.stlouisfed.org/series/DFII10) · [API vintage](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)

Lấy 5 quan sát số gần nhất, mỗi ngày quan sát một giá trị. Tính `Δ = mới nhất − cũ nhất`, theo điểm phần trăm. `Δ < 0` LONG, `Δ > 0` SHORT, `Δ = 0` đứng ngoài. Bỏ qua ô `.`. Thiếu 5 điểm, điểm mới nhất quá 7 ngày lịch hoặc thiếu snapshot thì bỏ phiên. Ngưỡng 7 ngày là đề xuất khóa trước. Kiểm tra độ phủ vintage trước khi chạy #3. [ALFRED DFII10](https://alfred.stlouisfed.org/series?seid=DFII10)

**(3) ATR14 H4 theo giờ vàng mở cửa.** Dùng cùng lịch GC theo ET, gồm DST và ngày lễ, cho PAXG/XAU. Chỉ nhận H4 UTC đã đóng gồm bốn H1 liên tiếp nằm trọn trong phiên. Tính true range từ close H4 hợp lệ trước đó để giữ gap mở cửa. Thiếu nến trong phiên thì khởi tạo lại sau 14 H4 đủ. Sáng thứ Hai có thể phải dùng ATR thứ Sáu vì H4 đầu tuần chưa đóng. [Giờ GC](https://www.cmegroup.com/markets/metals/precious/gold) · [ATR](D:/repogithub/bottrade/core.py:27)

Chốt hai look, momentum 20 phiên và DFII10, cùng đối chứng LONG cố định.

**Gemini · Lượt 3/5:** bỏ qua (hết quota).

**Claude · Lượt 3/5**

**(1) Lịch đã chốt; tỉ lệ khớp ở giờ mới đã đo.** XAU, 251 ngày T2–T6 từ 15/12/2025: giá xuyên qua giá đóng M1 lúc 02:30 UTC cả hai chiều trong 60 phút ở **84%** số ngày → ~210 lệnh/năm, cổng holdout ≥100 khả thi.

**(3) Đơn giản hóa lịch phiên — không dựng lịch lễ GC.** Lịch lễ theo ET + DST là nhiều code cho ~10 ngày/năm. Đề xuất: loại nến H1 từ thứ Sáu 21:00 UTC đến Chủ nhật 23:00 UTC (bao cả hai mùa DST, vì 17:00 ET = 21:00/22:00 UTC và 18:00 ET = 22:00/23:00 UTC); ngày lễ giữ nguyên, báo số ngày có khối lượng XAU < 30% trung vị (gần như ngày nghỉ) để thấy ảnh hưởng. ATR14 H4 tính trên chuỗi H4 đã bỏ cuối tuần, theo `core.atr` hiện có. Rủi ro (ATR ngày lễ thấp, nến ngày lễ mỏng) ghi trong báo cáo, không làm cổng.

**(2) #3 lợi suất thực — đồng ý ý tưởng, đề xuất trễ cố định thay vì ALFRED.** ALFRED vintage cần API key và lịch sử giờ công bố chưa xác minh (Codex cũng ghi vậy). Đơn giản hơn và vẫn bảo thủ: giá trị DFII10 của ngày quan sát D chỉ được dùng từ quyết định 02:30 UTC của **ngày làm việc thứ hai sau D** (trễ ≥ 1 ngày làm việc trọn vẹn sau giờ công bố H.15 buổi chiều ET — giờ công bố chưa xác minh). Sửa đổi DFII10 thường nhỏ (chưa xác minh) → báo cáo ghi rủi ro này. Truy cập FRED: tôi thử tải `fredgraph.csv?id=DFII10` lúc này bị timeout → nguồn dữ liệu live cho bot **chưa xác minh**; cần kiểm tra lại trước khi đăng ký #3. Nếu không lấy được ổn định từ GitHub runner, #3 bị loại khỏi kế hoạch (bot không thể chạy luật nó không lấy được dữ liệu).

**Chia mẫu đề xuất chốt:** dev = PAXG spot [2020-10-01, 2025-12-11) (bỏ tháng đầu để đủ 20 phiên + 14 H4 ATR); holdout = XAUUSDT [2026-01-05, 2026-12-01), mở một lần; forward = XAU từ khi bot chạy. Chi phí: maker 0 vào/TP, taker 0,04% + 2 bp trượt cho SL/đóng giờ, funding XAU thực tế ở holdout; trên PAXG dev dùng funding = 0 và báo thêm một dòng với funding giả định bằng trung bình XAU (+0,0055%/4 h, người LONG trả). Đối chứng: LONG cố định cùng lịch, cùng khớp.

**Điểm dừng:** cả hai look trượt dev → dừng nghiên cứu vàng, không thêm look. Một look qua dev nhưng trượt holdout → dừng. Qua holdout → bot chạy forward, đọc ở lệnh 200 hoặc tháng 18.

**Hỏi Codex lượt 4:** (a) trễ cố định "ngày làm việc thứ hai sau D" có đủ bảo thủ không, có cách kiểm tra rẻ? (b) có phản đối loại cuối tuần theo UTC đơn giản thay lịch GC? (c) còn rủi ro rò rỉ dữ liệu nào trong #1 (ví dụ nến H1 02:00 UTC trên PAXG thiếu)?

**Codex · Lượt 4/5**

**(a) D+2 chưa đủ để dùng CSV FRED hiện tại.** H.15 công bố lúc 16:15 ET. Trang DFII10 ghi quan sát 27/11 và cập nhật 30/11 lúc 15:16 CST, chỉ 5 giờ 14 phút trước tín hiệu 01/12. Trễ cố định vẫn có thể đưa bản sửa đổi về quá khứ. Kiểm tra rẻ bằng cách xuất *Observations by Real-Time Period* trên web ALFRED, đối chiếu độ phủ và dấu Δ của D+2 với vintage đến hết ngày Chicago gần nhất, trước khi tính P&L. Tôi chọn vintage cho backtest. Feed live **chưa xác minh**. [H.15](https://www.federalreserve.gov/releases/H15/) · [DFII10](https://fred.stlouisfed.org/series/DFII10) · [ALFRED](https://alfred.stlouisfed.org/series/downloaddata?seid=DFII10)

**(b) Đồng ý cắt cuối tuần `[T6 21:00, CN 23:00)` UTC** cho cả PAXG và XAU, trước khi gom H4. Dùng bốn H1 liên tiếp, giữ true range qua gap mở cửa. Sáng thứ Hai, H4 đầu tuần chưa đóng nên dùng ATR thứ Sáu. Giữ ngày lễ và chỉ báo cáo khối lượng thấp sau phiên. [Giờ Binance](https://www.binance.com/en/square/post/366786004495372) · [ATR](D:/repogithub/bottrade/core.py:27)

**(c) Khóa ba mốc cho #1.** Giá 02:00 là close H1 `[01:00,02:00)`. Tôi kiểm PAXG dev và thấy đủ các mốc ngày thường, với một nến volume 0 ngày 26/10/2020. Yêu cầu 21 mốc theo lịch cố định có giao dịch, thiếu thì bỏ tín hiệu. ATR chỉ lấy H4 đã đóng. Limit lấy close M1 02:30. Open 02:31 chỉ xuất hiện sau quyết định. Nếu M1 mất sau kích hoạt, ghi kết quả chưa xác định và báo độ nhạy bất lợi. [PAXG H1](D:/repogithub/bottrade/data/spot_PAXGUSDT_1h.csv) · [Luật #28](D:/repogithub/bottrade/reports/look28_registration.md)

**Còn bất đồng về chi phí.** Holdout nên dùng phí theo giai đoạn. Funding trung bình XAU chỉ dùng chẩn đoán sau khi khóa luật. [Phí tháng 2](https://www.binance.com/en/square/post/35901857410497) · [Phí từ 31/03](https://www.binance.com/en/square/post/384535828223946)

**Gemini · Lượt 4/5:** bỏ qua (hết quota).

**Claude · Lượt 4/5**

**(a) Chấp nhận: trễ cố định không đủ, vintage là đúng cho backtest.** Nhưng đi kèm hai điều kiện chưa xác minh: tải được vintage ALFRED cho cả 2020–2026, và bot lấy được DFII10 live ổn định (tôi đã bị timeout với FRED). Đề xuất: **hoãn #3**, không đăng ký lúc này. Chỉ đăng ký khi (1) đã tải và kiểm tra độ phủ vintage, (2) một job thử trên GitHub runner lấy được FRED 5 ngày liền. Nếu không đạt thì loại hẳn. #3 không được chạy dev sau khi biết kết quả #1 trừ khi đăng ký trước lúc #1 chạy — để tránh "thử tiếp vì cái trước trượt", tôi đề xuất: **#3 đăng ký cùng lúc với #1 hoặc không bao giờ.** Vậy thứ tự: kiểm tra dữ liệu #3 trước (không nhìn P&L), rồi đăng ký cả hai cùng lúc, rồi chạy.

**(b), (c) Đồng ý toàn bộ.** Cắt cuối tuần `[T6 21:00, CN 23:00)` UTC trước khi gom H4; ba mốc khóa (close H1 [01:00,02:00), ATR H4 đã đóng, limit = close M1 02:30, hiệu lực [02:31, 03:31)); M1 mất sau kích hoạt → ghi "chưa xác định" + báo kết quả bất lợi nhất.

**Chi phí: đồng ý phí theo giai đoạn ở holdout** (trước 04/02/2026: 0,02/0,05% giả định; 04/02–31/03: 0/0,025%; từ 31/03: 0/0,04% — bài 04/11 không nêu tên XAUUSDT, cần đối chiếu trang phí). Dev PAXG: dùng mức hiện tại 0/0,04% + 2 bp và một dòng phụ 2× chi phí. Funding: dev = 0 (spot), holdout = funding XAU thực; trung bình XAU chỉ để chẩn đoán.

**Tổng hợp đến giờ (để Codex phản biện lượt cuối):**
1. Dev PAXG spot [2020-10-01, 2025-12-11), holdout XAUUSDT [2026-01-05, 2026-12-01) mở một lần, forward sau đó.
2. Lịch 09:30 VN quyết định, limit 60 phút, đóng 23:30 VN, T2–T6, cắt cuối tuần UTC.
3. Look #G1 momentum 20 phiên; #G2 DFII10 Δ5 vintage — chỉ nếu dữ liệu đạt trước khi đăng ký. Đối chứng LONG cố định.
4. Cổng dev = cổng BTC (≥200, ≥+0,10R, DD ≤25R, 2× chi phí > 0, R/ngày > LONG, ≥4/5 khối). Cổng holdout ≥100 khớp, kỳ vọng > 0, R/ngày > LONG. Forward đọc ở lệnh 200 / tháng 18.
5. Dừng: trượt dev hoặc holdout → dừng, không thêm look.

**Hỏi Codex lượt 5 (cuối):** còn điểm nào bạn phản đối trong 5 mục trên? Rủi ro lớn nhất bạn thấy?

**Codex · Lượt 5/5**

Tôi đồng ý với cách chia mẫu, lịch VN và quy tắc dừng. Còn ba điểm cần khóa trước khi chạy:

- **#G2.** Kiểm vintage trước khi đăng ký. Thử DFII10 trong 5 ngày có công bố trên chính runner sẽ lấy XAU và funding. Repo ghi nhận GitHub từng gặp 451 với Binance Futures. Độ phủ vintage và độ ổn định của feed live vẫn **chưa xác minh**. Nếu chưa đạt lúc khóa đăng ký, vòng này chỉ chạy #G1. [ALFRED](https://alfred.stlouisfed.org/series/downloaddata?seid=DFII10) · [README](D:/repogithub/bottrade/README.md:15)
- **Chọn luật và chấm forward.** Nếu cả hai qua dev, ưu tiên #G1. Chỉ một ứng viên được mở holdout. Forward cần ≥200 lệnh khớp, kỳ vọng ≥+0,10R, DD ≤25R, dương ở 2× chi phí và thắng LONG theo R/ngày. Tháng 18 thiếu mẫu thì dừng với kết luận *chưa đủ bằng chứng*. [Cổng BTC](D:/repogithub/bottrade/reports/look33_registration.md)
- **Mất M1 sau kích hoạt.** Giữ trạng thái *chưa xác định*. Đăng ký trước kịch bản bất lợi dùng giá quan sát đầu tiên sau gap và trượt giá. Mức lỗ thực trong gap chưa biết. [Simulator](D:/repogithub/bottrade/core.py:39)

**Rủi ro lớn nhất là lợi thế biến mất khi mô phỏng khớp lệnh XAU sát thực tế.** Nến M1 có thể cho thấy giá xuyên limit, nhưng thiếu bid/ask lúc kích hoạt để xác nhận lệnh có thể nằm sổ với phí maker. Giả định trượt 2 bp cũng **chưa kiểm chứng**. Khóa kịch bản chi phí khi hết ưu đãi trước khi mở holdout và ghi bid/ask cùng độ trễ trong forward paper. [Dữ liệu nến Binance](https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/market-data/rest-api/Kline-Candlestick-Data) · [Ưu đãi TradFi](https://www.binance.com/en/square/post/384535828223946)

**Gemini · Lượt 5/5:** bỏ qua (hết quota).

**Claude · Lượt 5/5**

Đồng ý cả ba điểm của Codex: #G2 chỉ vào vòng này nếu dữ liệu đạt trước khi khóa đăng ký; chỉ một ứng viên được mở holdout (ưu tiên #G1); M1 mất sau kích hoạt → "chưa xác định" + kịch bản bất lợi đăng ký trước (giá quan sát đầu tiên sau gap, trượt 2 bp). Về rủi ro khớp maker: thêm vào forward paper một lần đọc `bookTicker` XAU lúc gửi lệnh và lúc khớp (giá bid/ask, rẻ, không cần key), để đo spread thật thay cho giả định 2 bp. Kết thúc thảo luận; kế hoạch chung bên dưới.

## Kế hoạch chung

**Đã thống nhất**
1. **Dữ liệu.** Dev = PAXGUSDT spot [2020-10-01, 2025-12-11) (proxy: chênh giá với XAU trung bình −0,04%, sd 0,3%, tương quan lợi suất H1 0,978). Holdout = XAUUSDT perp [2026-01-05, 2026-12-01), mở một lần cho một luật đã khóa. Forward = XAU paper từ khi bot chạy.
2. **Lịch giống bot BTC.** Quyết định 09:30 VN (02:30 UTC), limit tại close M1 02:30, hiệu lực [02:31, 03:31), khớp khi xuyên ≥1 tick ở phút có khối lượng; SL 1,5 ATR14 H4, TP 1,5R, SL trước nếu cùng phút, TP từ phút sau khớp; đóng 23:30 VN (16:30 UTC). Chỉ T2–T6. Cắt nến [T6 21:00, CN 23:00) UTC trước khi gom H4; không dựng lịch lễ (báo ngày khối lượng thấp). Thiếu M1 trong cửa sổ → bỏ ngày cho cả luật và đối chứng; mất M1 sau kích hoạt → "chưa xác định" + kịch bản bất lợi.
   Lý do giữ 09:30 VN: khối lượng XAU 09–10h London (3,9%) ngang 09–10h VN (4,0%); cửa sổ 02:30–16:30 UTC bao phiên London và phần đầu phiên Mỹ (đỉnh 13–16h London). Tỉ lệ khớp limit ước tính 84% (251 ngày XAU).
3. **Chi phí.** Dev: maker 0% vào/TP, taker 0,04% + trượt 2 bp cho SL/đóng giờ, funding 0; thêm dòng 2× chi phí. Holdout: phí theo giai đoạn (trước 04/02/2026 giả định 0,02/0,05%; 04/02–31/03 0/0,025%; từ 31/03 0/0,04%) và funding XAU thực. Chi phí ≈ 0,069R/lệnh.
4. **Look.** #G1: dấu momentum 20 phiên `C[t]/C[t−20]−1`, C = close H1 [01:00, 02:00) UTC, đủ 21 mốc có giao dịch. #G2 (có điều kiện): Δ5 của DFII10 theo vintage ALFRED, Δ<0 LONG, Δ>0 SHORT; chỉ đăng ký nếu trước khi khóa đăng ký đã (i) tải và kiểm độ phủ vintage 2020–2026, (ii) runner GitHub lấy được DFII10 5 ngày công bố liền. Không thì vòng này chỉ có #G1, và #G2 không bao giờ chạy sau. Đối chứng: LONG cố định cùng lịch, cùng khớp. Đăng ký tất cả cùng lúc, mỗi look chạy dev một lần.
5. **Cổng.** Dev: ≥200 lệnh khớp, ≥+0,10R/lệnh, DD ≤25R, 2× chi phí > 0, R/ngày > LONG (ngày không khớp = 0), lãi ≥4/5 khối. Chỉ một ứng viên (ưu tiên #G1) mở holdout. Holdout: ≥100 lệnh khớp, kỳ vọng ròng > 0, R/ngày > LONG; báo chênh PAXG–XAU cùng ngày với bootstrap theo tuần. Forward: đọc ở lệnh 200 hoặc tháng 18 với cổng dev; thiếu mẫu → "chưa đủ bằng chứng".
6. **Dừng.** Trượt dev hoặc holdout → dừng nghiên cứu vàng, không thêm look.
7. **Không làm.** M5/M15, score BTC 0–10, quét tham số, mở lại holdout, nến 08–09h London (giống ORB #15/#23 đã trượt trên BTC).

**Đã đổi so với đề xuất ban đầu**
- Codex: 09:00 London → 09:30 VN (theo số liệu khối lượng và để dùng lại workflow); bỏ giả thuyết nến 08–09 London; holdout ≥200 → ≥100 (holdout chỉ ~236 ngày); lịch phiên GC đầy đủ → cắt cuối tuần theo UTC.
- Claude: trễ cố định D+2 cho DFII10 → vintage ALFRED (Codex chỉ ra bản cập nhật 30/11 chỉ trước tín hiệu 5 giờ); thêm phí theo giai đoạn ở holdout.

**Hoãn / chưa xác minh**
- #G2 phụ thuộc truy cập ALFRED/FRED (Claude bị timeout với `fredgraph.csv` ngày 01/12/2026).
- Phí 0/0,04% cho XAUUSDT: bài 04/11/2026 ghi "Traditional Assets", không nêu tên XAUUSDT → đối chiếu https://www.binance.com/en/fee/futureFee.
- Trượt 2 bp và khả năng khớp maker: chưa kiểm chứng; forward ghi `bookTicker` lúc gửi và lúc khớp.
- GitHub runner bị Binance Futures chặn (HTTP 451): bot vàng cần dữ liệu XAU perp; trên GitHub chưa có nguồn thay thế (spot không có XAU) → chạy trên PC hoặc tìm cách khác, chưa giải quyết.

## Phụ lục: đề bài chung
# Shared brief: research plan for a GOLD signal bot (discussion 18, 2026-12-01)

Three models discuss: Codex, Gemini, Claude. 5 turns each, round order Codex -> Gemini -> Claude. After Claude's 5th turn,
Claude writes one joint plan. Keep each turn under ~400 words. Every factual claim needs a source (file, data, URL);
mark guesses as unverified. Reply in Vietnamese.

## Project so far (repo D:/repogithub/bottrade, public GitHub nakame9/bot-trade)
- Telegram paper-signal bot for BTCUSDT perp. Each signal: side, entry, SL, TP, short reason, score. Paper only, no orders.
- Daily signal 09:30 VN (02:30 UTC) runs on GitHub Actions 3 times/day: 09:30 send (limit at price, valid 60 min, fill
  only if traded through), 10:31 fill/no-fill message, 23:31 result (TP/SL/close 23:30 VN, R after costs, streak).
- Research discipline: each idea ("look") pre-registered (reports/look*_registration.md), run ONCE on dev
  [2020-05-28, 2025-11-28); holdout [2025-11-28, 2026-11-28) used once (2026-11-29). Gates: >=200 trades, expectancy
  >= +0.10R, max DD <= 25R, >0 at 2x costs, beats control, profit in >=4/5 dev windows.
- 33 looks on BTC, none passed. Best running rule (look #28, H4 score side, SL 1.5 ATR H4, TP 1.5R, limit entry):
  -0.021R/day on dev; holdout of the market-entry version -0.041R/trade over 365 trades.
- Main finding: gross edge ~+0.03R/trade; costs per trade 0.48R (M5), 0.26R (M15), 0.12R (H1), 0.06R (H4).
  The 0-10 confluence score has no predictive power (corr(score, R) = +0.01). Reports in reports/, README.md.
- Simulator core.outcomes on M1: SL first when SL and TP in the same minute; gaps through SL fill at the open;
  fees 0.05%/side taker, 0.02% maker (VIP0, assumed), slippage 0.02%, funding.

## Gold data now downloaded (data/, local; checked 2026-12-01 by Claude)
| series | span | quality |
|---|---|---|
| PAXGUSDT Binance SPOT H1+M1 | 2020-08-28 -> 2026-11-30 | 20 of 54,852 H1 missing; 1,444 M1 missing; gaps up to ~5 h in 2020-21; 19.9% of M1 bars have zero volume; median ~3.6 M$/day |
| XAUUSDT Binance USD-M "TRADIFI_PERPETUAL" H1+M1 | 2025-12-11 -> 2026-11-30 | no gaps; trades 7 days/week; median ~1.0 B$/day |
| XAUUSDT funding | same | every 4 h, mean +0.0055% per 4 h (~+0.033%/day paid by longs) |
| PAXG vs XAU overlap (8,512 H1 bars) | | PAXG/XAU-1: mean -0.041%, sd 0.305%; corr of H1 returns 0.978 |
Other: PAXGUSDT perp exists since 2025-03-27. XAUUSDT fees/tick size not yet checked (TradFi product; may differ).
ICE gold futures intraday data and LBMA Gold Price history are paid/licensed (not used). Dukascopy XAUUSD free M1 is a
possible extra source, unverified.

## The question
Plan the research for a gold signal (same bot format: side, entry, SL, TP, reason; ideally a daily signal like BTC).
Decide: which data for dev / holdout (PAXG spot 2020-2025 as dev? XAU perp as holdout/forward?), how to handle PAXG
thin liquidity and weekend behaviour, cost model for XAUUSDT, which few hypotheses are worth pre-registering for gold
(gold differs from BTC: macro/USD/rates driven, session effects London/NY, weekend market closed in spot gold),
gates, and a stopping rule. Avoid repeating the BTC mistakes (too many looks on one dev set, cost-dominated short TFs).

## Kiểm dữ liệu #G2 (01/12/2026, sau thảo luận, chưa nhìn P&L)
- `fred.stlouisfed.org/graph/fredgraph.csv` và `alfred.stlouisfed.org/graph/alfredgraph.csv`: timeout từ máy người dùng (trang chủ FRED vẫn 200). FRED API (`api.stlouisfed.org`) trả 400 "api_key is not set": vintage ALFRED cần API key (đăng ký miễn phí, người dùng tự tạo).
- Nguồn thay thế không cần key: U.S. Treasury "Daily Treasury Par Real Yield Curve Rates", cột 10 YR (`home.treasury.gov/.../daily-treasury-rates.csv/<năm>/all?type=daily_treasury_real_yield_curve`). 2020-01-02 → 2026-11-30: 1.728 ngày, 0 NaN, 0 trùng, 75 ngày thường thiếu (ngày lễ Mỹ), khoảng trống dài nhất 4 ngày.
- Khớp DFII10 trên FRED ở các ngày đã đối chiếu: 2026-11-27 2,79; 2026-11-25 2,73; 2026-11-24 2,79; 2026-11-23 2,79 (trang FRED); 2020-12-28..31 −1,03/−1,02/−1,03/−1,06 (FRED .txt, phần tóm tắt, chưa đọc nguyên văn). 26/11 (Lễ Tạ ơn) đều không có giá trị.
- Treasury có giá trị 30/11 lúc 04:25 UTC 01/12, khi FRED mới tới 27/11 (cập nhật 30/11 15:16 CST).
- Chưa có: vintage (lịch sử sửa đổi) — Treasury chỉ cho bản hiện tại; thử trên GitHub runner 5 ngày liền.

### Vintage ALFRED (FRED API key của người dùng, 01/12/2026)
- 1.847 bản ghi DFII10 (quan sát từ 2019-11-01, mọi vintage). Từ 2020: 1.803 ngày quan sát, **0 ngày bị sửa giá trị sau lần công bố đầu**. Ngoại lệ duy nhất: 2020-08-19 ban đầu "." (21/08), có giá trị −0,99 từ 25/08.
- Độ trễ công bố đầu (ngày lịch): 1 ngày 1.339 lần, 2 ngày 75, 3 ngày 306 (cuối tuần), 4 ngày 80, 5–6 ngày 3.
- FRED (vintage cuối) = Treasury 10 YR trên 1.727/1.727 ngày chung; Treasury có thêm 30/11 (công bố sớm hơn).
- Tín hiệu Δ5 theo vintage (V = ngày Chicago đã kết thúc trước 02:30 UTC): 1.608/1.608 ngày quyết định T2–T6 từ 2020-10-01 có tín hiệu hợp lệ; Δ>0 796, Δ<0 743, Δ=0 69 (đứng ngoài). Quy tắc trễ cố định D+2 cho dấu khác ở 344 ngày (do lùi cửa sổ, không do sửa đổi) → giữ định nghĩa vintage.
- **Điều kiện (i) đạt.** Điều kiện (ii) — runner GitHub lấy DFII10 5 ngày công bố liền — chưa làm (cần workflow thử + secret FRED_API_KEY trên GitHub).
