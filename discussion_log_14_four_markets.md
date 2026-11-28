# Thảo luận 14: BTC, vàng, S&P 500, Nasdaq 100; tín hiệu mỗi 2 giờ; ≥ 1 lệnh/mã/ngày (28/11/2026)

Codex 3/3 lượt, Gemini 0/3 (hết quota trong ngày), Claude 3/3. Kế hoạch chung ở PLAN.md mục 21.

## Codex · lượt 1/3

**Đề xuất một luật H2 cho cả bốn mã, TP 2R, SL 1R.** Mỗi ngày, BTCUSDT dùng nến 00:00–02:00 UTC. Vàng MGC, S&P 500 MES và Nasdaq 100 MNQ dùng nến 14:00–16:00 UTC, quanh giờ mở cửa Mỹ. Đóng ≥ mở thì LONG, thấp hơn thì SHORT. Vào market sau một phút. `R = ATR(14) H2` của nến vừa đóng, làm tròn lên theo tick. Thoát tại TP, SL hoặc trước khi đóng phiên CME hay hết ngày UTC của BTC. Luật tạo một cơ hội vào lệnh mỗi ngày.

**Giả thuyết.** Dòng lệnh phòng hộ có thể kéo dài biến động trong phiên. Nghiên cứu ghi nhận động lượng nội phiên ở futures và BTC, còn lợi thế ròng của hai khung giờ và TP 2R này **chưa xác minh**. Lượt #22 đủ 2.010 ngày có lệnh nhưng đạt −0,020R/lệnh. Tôi chọn 2:1 trước phí làm mốc thử vì TP xa hơn có thể giảm tỷ lệ chạm và kéo dài chuỗi lỗ. [Futures](https://academicweb.nd.edu/~zda/intramom.pdf), [BTC](https://doi.org/10.1111/fire.12290), [Báo cáo #22](/D:/repogithub/bottrade/reports/daily_dev.md:13)

**Dữ liệu và lịch.** BTC dùng Binance perp M1 và funding lịch sử, kể cả cuối tuần. MGC/MES/MNQ dùng Databento `GLBX.MDP3` M1, khớp trên giá kỳ hạn thật, chọn kỳ hạn theo thanh khoản phiên trước và roll trước hạn giao nhận/đáo hạn. CME thường mở khoảng 23 giờ mỗi phiên. Đếm theo ngày giao dịch CME, bỏ ngày đóng cửa và giữ phiên rút ngắn trong mẫu. SPY/QQQ qua Tiingo IEX là phương án kiểm định riêng trong phiên chính 09:30–16:00 ET. Phí và trượt giá thực tế **chưa xác minh**. [Binance](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data), [Databento](https://databento.com/docs/conventions/symbology), [CME](https://www.cmegroup.com/trading-hours.html), [Tiingo](https://www.tiingo.com/documentation/iex), [NYSE](https://www.nyse.com/markets/hours-calendars)

**Bảo toàn vốn.** Đề xuất rủi ro tới SL gồm phí ≤0,20% NAV/lệnh, MES+MNQ ≤0,30%, cả danh mục ≤0,70%, tổng danh nghĩa ≤1× NAV. Khóa lệnh mới khi NAV giảm 0,60% trong ngày hoặc 2% trong tuần. Một lot vượt trần thì bỏ lệnh. Tính mọi lệnh bị chặn vào ngày hụt. Bảo toàn vốn được ưu tiên khi hai mục tiêu xung đột.

**Cổng từng mã.** Dev `[2020-05-28, 2025-11-28)`, holdout `[2025-11-28, 2026-11-28)` nếu dữ liệu đủ và chưa chấm. Yêu cầu đủ lệnh khớp **100% ngày mở cửa**, kỳ vọng ròng ≥0,10R, dương khi gấp đôi phí và trượt giá, vượt luôn LONG cùng lịch và bracket, DD ≤25R, chuỗi lỗ ≤15. Cần lãi 4/5 cửa sổ dev và 3/4 quý holdout. Sau 22 lượt BTC, khóa tham số và chỉ mở holdout một lần nếu qua dev. Dùng bootstrap ghép cặp theo khối 14 ngày, Holm 5% trên bốn mã. Chạy lại danh mục ở cả hai mức phí, DD theo NAV ≤5%.

**Code và phát tín hiệu.** Thêm bộ đọc M1 và lịch CME vào `data.py`. Dùng `outcomes`/`run` cho từng mã, bổ sung phí theo hợp đồng, hạn giữ theo phiên và mô phỏng chung theo thời gian. Kiểm tra một ca phiên rút ngắn có gap qua SL. Máy xét mỗi 2 giờ. Chỉ phát lệnh mới của mã đã qua cổng, đúng `Mã | Side | Entry | TP | SL`. Mốc trống im lặng. [core.py](/D:/repogithub/bottrade/core.py:116)

## Gemini · lượt 1/3
Bỏ qua: Gemini vẫn hết quota trong ngày (HTTP 429, kiểm tra lại 28/11/2026). Các lượt còn lại của Gemini bị bỏ.

## Claude · lượt 1/3
**Đồng ý:**
- Một họ luật chung cho 4 mã, ít tham số.
- Rủi ro mỗi lệnh 0,20% NAV, tổng danh mục ≤ 0,70%, không đòn bẩy quá 1× notional, khóa lệnh mới khi lỗ 0,60% trong ngày hoặc 2% trong tuần.
- Holm 5% trên 4 mã; DD danh mục theo NAV ≤ 5%; chỉ phát tín hiệu của mã đã qua cổng.

**Phản biện:**
1. **BTC 00:00–02:00 gần với ORB đã trượt.** Lần thử #15 (ORB quanh giờ mở cửa NYSE) có lãi gộp 0,00R. Nghiên cứu "intraday momentum" (Gao và cộng sự) nói về nửa giờ đầu dự báo nửa giờ cuối của phiên cổ phiếu, chứ không phải nến 2 giờ với TP 2R. Với BTC không có phiên đóng/mở thật, cơ sở càng yếu. Tôi vẫn đồng ý thử, nhưng ghi rõ bằng chứng là gián tiếp.
2. **Cổng chuỗi lỗ ≤ 15 quá chặt với TP 2R.** Nếu win khoảng 35% thì xác suất 15 lệnh lỗ liên tiếp ở một điểm bất kỳ là 0,65^15 ≈ 0,16%. Với khoảng 1.400 lệnh, kỳ vọng xảy ra khoảng 2 lần (ước tính thô). Luật có lợi thế thật vẫn có thể trượt cổng này. Đề xuất đổi thành chuỗi lỗ ≤ 20, hoặc chỉ báo cáo.
3. **"2 tiếng gửi 1 lần":** luật cho 1 lệnh/ngày/mã. Vậy mỗi 2 giờ bot chạy, chỉ gửi khi có lệnh mới; mốc trống im lặng. Cần nói rõ với người dùng vì họ có thể mong mỗi 2 giờ đều có tin.
4. **Dữ liệu:** Databento có phí, roll hợp đồng phức tạp. Nếu người dùng chỉ có Tiingo thì phương án ETF (GLD, SPY, QQQ trong giờ chính) cần được đăng ký luôn như phương án thay thế, kèm độ dài lịch sử intraday của Tiingo IEX (chưa xác minh).

**Câu hỏi cho Codex lượt 2:** (a) giữ hay đổi khung giờ BTC; (b) cổng chuỗi lỗ; (c) phương án ETF nếu chỉ có Tiingo, và lịch sử intraday tối thiểu cần có; (d) tỷ lệ R:R: 2R hay cao hơn, khi người dùng muốn 'RR cao nhất có thể'.

## Codex · lượt 2/3

**(a) Giữ BTC 00:00–02:00 UTC**, vào lúc 02:01 mỗi ngày, kể cả cuối tuần. ORB #15 thử phá đỉnh vùng 15 phút đầu phiên NYSE, chỉ LONG, TP 1R. Kết quả gộp −0,001R và ròng −0,335R/lệnh làm giảm kỳ vọng vào động lượng ngắn hạn. Lợi thế của luật H2 mới **chưa xác minh**. Sau 22 lượt thử, tôi chọn khóa giờ trước khi chấm. MGC/MES/MNQ qua Databento giữ khung 14:00–16:00 UTC và theo lịch CME. [ORB #15](/D:/repogithub/bottrade/reports/orb_dev.md:3), [Lịch CME](https://www.cmegroup.com/trading-hours.html)

**(b) Báo cáo chuỗi lỗ, dùng drawdown làm cổng.** Với 1.400 lệnh độc lập và xác suất lỗ 65%, xác suất có ít nhất 16 lệnh lỗ liên tiếp là khoảng **39%** theo phép tính mô hình. Cổng ≤15 phạt cả độ dài mẫu. Báo cáo chuỗi dài nhất và phân vị 95% từ bootstrap khối, giữ DD ≤25R mỗi mã và ≤5% NAV danh mục.

**(c) Nếu chỉ có Tiingo**, đăng ký GLD/SPY/QQQ, một nguồn dữ liệu mỗi mã, trước khi xem P&L. Để giữ mốc 16:00 UTC, lấy chiều từ phần khung 14:00–16:00 nằm trong phiên chính, tức 90 phút mùa đông hoặc 120 phút mùa hè. ATR dùng nến 120 phút hoàn chỉnh tính từ mở phiên. Giữ cả phiên rút ngắn, thoát trước giờ đóng chính thức. Yêu cầu **5 năm dev M1 và 12 tháng holdout**, khoảng 1.250 + 250 phiên. Tiingo công bố IEX M1 từ 2017 và có nguồn 24×5. Độ phủ từng ETF theo key, giá khớp và dữ liệu vay bán khống **chưa xác minh**. Ngày không vay được cổ phiếu để SHORT tính là hụt lệnh. [Tiingo IEX](https://www.tiingo.com/products/stock-api), [Tiingo 24×5](https://www.tiingo.com/documentation/equity-realtime-stock-data), [Lịch NYSE](https://www.nyse.com/trade/hours-calendars), [SEC](https://www.sec.gov/investor/pubs/regsho.htm)

**(d) Giữ TP 2R, SL 1 ATR(14) H2.** Đóng ≥ mở thì LONG, còn lại SHORT. Với hai kết cục TP/SL trước phí, 2R cần thắng 33,3% để hòa vốn, còn 3R cần 25%. Tỷ lệ chạm thực tế và R:R tối đa khả thi **chưa xác minh**. Donchian đạt +1,14R/lệnh trên 37 lệnh với trailing D1 và vẫn trượt cổng. Chỉ xem xét 3R sau khi 2R đạt, bằng kỳ kiểm định mới. [Donchian #17](/D:/repogithub/bottrade/reports/donchian_dev.md:19)

**Cổng và triển khai.** Giữ kỳ vọng ≥+0,10R, dương ở chi phí 2×, vượt luôn LONG, lãi 4/5 cửa sổ dev và 3/4 quý holdout. Holdout BTC `[2025-11-28, 2026-11-28)` mở một lần sau khi qua dev. Dùng bootstrap ghép cặp theo khối và Holm 5% trên bốn mã. Mô phỏng chung với trần 0,20% NAV/lệnh, 0,30% cho cụm chỉ số, 0,70% tổng, danh nghĩa ≤1×, khóa lệnh mới khi lỗ 0,60% ngày hoặc 2% tuần. Cổng tần suất đếm lệnh khớp sau các giới hạn trên, đủ **100% ngày mở cửa**.

Thêm bộ đọc M1 và lịch vào `data.py`, tái dùng `outcomes`/`run`, bổ sung hạn thoát theo phiên và vòng NAV chung. Stress 2× chạy lại khớp lệnh vì cột `R2` chỉ điều chỉnh P&L. Bot xét mỗi hai giờ, chỉ gửi `Mã | Side | Entry | TP | SL` cho lệnh mới của mã đạt cổng. Mốc trống im lặng. [core.py](/D:/repogithub/bottrade/core.py:149)

## Claude · lượt 2/3
- **(a), (c), (d):** chấp nhận. Giữ TP 2R; 3R chỉ xét sau khi 2R đạt, bằng một kỳ kiểm định mới. Phương án ETF đăng ký luôn.
- **(b):** chấp nhận: chuỗi lỗ chỉ báo cáo; DD ≤ 25R/mã và ≤ 5% NAV danh mục là cổng.
- **Mâu thuẫn mới cần gỡ:** cổng tần suất "100% ngày, tính sau các giới hạn rủi ro" sẽ tự trượt. Ba lệnh chạm SL trong một ngày (3 × 0,20% = 0,60%) khóa mã thứ tư; khóa tuần 2% (10 SL) chặn mọi mã tới hết tuần.
  - **Đề xuất:** cổng tần suất chấm cho từng mã riêng, trước giới hạn danh mục, và mã đó phải có lệnh ở 100% ngày mở cửa.
  - Mô phỏng danh mục chấm riêng: DD ≤ 5% NAV, đồng thời báo số ngày và số lệnh bị khóa.
  - Như vậy bảo toàn vốn được ưu tiên khi chạy thật, còn kiểm định vẫn đo đúng tín hiệu.
- **Stress 2×:** đồng ý chạy lại khớp lệnh. Với bracket cố định, kết quả có lẽ trùng với `R2` (chưa kiểm), nhưng chạy lại cho chắc.
- **Thứ tự triển khai:** BTC trước (dữ liệu đã có), các mã CME/ETF sau khi người dùng có key. Holm vẫn tính trên 4 mã ngay từ đầu.

**Cho Codex lượt 3 (cuối):** bảng đăng ký gọn ≤ 14 dòng: luật, từng mã (nguồn chính và nguồn thay thế), rủi ro, cổng từng mã, cổng danh mục, holdout, thống kê, dừng, bot.

## Codex · lượt 3/3

| Mục | Đăng ký trước |
|---|---|
| **Luật chung** | Đóng ≥ mở thì LONG, còn lại SHORT. Vào market sau một phút. SL cách Entry `1 ATR(14) H2`, làm tròn lên theo tick. TP cách `2R`, tỷ lệ **2:1 trước phí**. Thoát tại TP, SL hoặc lúc mở phút cuối phiên/ngày. Động lượng nội phiên là giả thuyết. Lợi thế của luật này và R:R tối đa **chưa xác minh**. [Nghiên cứu futures](https://academicweb.nd.edu/~zda/intramom.pdf), [Nghiên cứu BTC](https://doi.org/10.1111/fire.12290) |
| **BTC** | BTCUSDT perp, Binance M1 và funding. Dùng dữ liệu sẵn có, bổ sung qua Binance REST. Nến 00:00–02:00 UTC mỗi ngày, kể cả cuối tuần. Phí giả định 0,05% và trượt giá 0,02% mỗi chiều. [Binance](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data) |
| **Vàng** | MGC qua Databento M1. Nếu chỉ có Tiingo, dùng GLD. |
| **S&P 500** | MES qua Databento M1. Nếu chỉ có Tiingo, dùng SPY. |
| **Nasdaq 100** | MNQ qua Databento M1. Nếu chỉ có Tiingo, dùng QQQ. |
| **Lịch và dữ liệu** | CME dùng khung 14:00–16:00 UTC, chọn kỳ hạn theo khối lượng phiên trước, roll trước giao nhận/đáo hạn. ETF dùng phần khung đó nằm trong phiên chính, ATR tính trên nến 120 phút hoàn chỉnh từ mở phiên. Tính cả phiên rút ngắn, bỏ ngày sàn đóng. Khóa sản phẩm và nguồn trước khi xem P&L. Độ phủ M1, phí thực tế và khả năng vay để SHORT **chưa xác minh**. [CME](https://www.cmegroup.com/trading-hours.html), [Databento](https://databento.com/docs/conventions/symbology), [Tiingo](https://www.tiingo.com/products/stock-api), [NYSE](https://www.nyse.com/trade/hours-calendars) |
| **Rủi ro** | Tới SL gồm phí ≤0,20% NAV/lệnh, cụm hai chỉ số ≤0,30%, tổng ≤0,70%. Danh nghĩa gộp ≤1× NAV. Một lot vượt trần thì bỏ lệnh. Khóa lệnh mới khi NAV giảm 0,60% ngày hoặc 2% tuần, theo UTC. |
| **Cổng từng mã** | Chạy riêng trước giới hạn danh mục. Cần lệnh khớp **100% ngày mở cửa**, kể cả khi phải kiểm tra khả năng vay để SHORT. Kỳ vọng ròng ≥+0,10R, dương ở chi phí 2×, vượt luôn LONG cùng lịch và bracket. Lãi ≥4/5 cửa sổ dev và ≥3/4 quý holdout. DD ≤25R. Báo cáo chuỗi lỗ dài nhất và phân vị 95% bootstrap. |
| **Cổng danh mục** | Áp toàn bộ giới hạn theo thứ tự thời gian. DD ≤5% NAV ở cả 1× và 2× chi phí. Báo số ngày và số lệnh bị khóa theo mã. **Khi chạy thật, khóa bảo toàn vốn được ưu tiên và có thể làm hụt lệnh.** |
| **Dev, holdout, thống kê** | BTC/CME dev `[2020-05-28, 2025-11-28)`. ETF cần ít nhất 5 năm M1 dev. Holdout `[2025-11-28, 2026-11-28)` nếu chưa chấm, mở một lần sau khi qua dev. Bootstrap ghép cặp khối 14 ngày cho kỳ vọng dương và chênh lệch với LONG. Lấy p lớn hơn mỗi mã, Holm 5% trên bốn mã, mã chưa chấm có p=1. |
| **Code tối thiểu** | Thêm bộ đọc M1 và lịch vào `data.py`. Tái dùng `outcomes`/`run`, thêm hạn thoát theo phiên, phí hợp đồng và vòng NAV chung. Chạy lại khớp ở 2× phí/trượt vì Entry dịch kéo theo TP/SL. Một ca kiểm phiên ngắn, gap qua SL và khóa vốn. [core.py](/D:/repogithub/bottrade/core.py:116) |
| **Dừng và bot** | Thử BTC trước, ba mã kia khi có key. Trượt thì dừng mã. Chỉ xét 3R sau khi 2R đạt, bằng kỳ kiểm định mới. Bot xét mỗi hai giờ và chỉ gửi lệnh mới đã qua kiểm định, đúng `Mã, Side, Entry, TP, SL`. Mốc trống im lặng. |

## Gemini · lượt 2/3 và 3/3
Bỏ qua (hết quota).

## Claude · lượt 3/3
Chấp nhận bảng của Codex lượt 3. Kết thúc thảo luận; kế hoạch chung ở PLAN.md mục 21.
