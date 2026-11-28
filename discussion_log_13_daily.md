# Thảo luận 13: luật BTC có ít nhất 1 lệnh mỗi ngày (28/11/2026)

Codex 3/3 lượt, Gemini 0/3 (hết quota trong ngày), Claude 3/3. Kế hoạch chung ở PLAN.md mục 20.

## Codex · lượt 1/3

**Đề xuất duy nhất: mỗi ngày mở đúng một lệnh BTCUSDT perp theo động lượng 7 ngày.** Lúc 00:01 UTC, vào market theo giá mở M1. So giá đóng D1 vừa hoàn tất với giá đóng 7 ngày trước. Bằng hoặc cao hơn thì LONG, thấp hơn thì SHORT. Đặt SL cách giá khớp `1 × ATR(14) D1` đã biết. Thoát khi chạm SL hoặc lúc 23:59 UTC, dùng giá đóng M1 23:58 làm đại diện. Một vị thế tối đa, không TP cố định hay trailing. Lịch này tạo một vòng giao dịch mỗi ngày đủ dữ liệu, kể cả cuối tuần.

Nghiên cứu ghi nhận động lượng BTC ở chân trời tuần. Giả thuyết ở đây là chiều đó còn hữu ích trong ngày kế tiếp. Tôi nghiêng về khả năng trượt vì phải trả phí hai chiều mỗi ngày, kể cả khi chiều giữ nguyên. Lợi thế ròng của luật này **chưa xác minh**. [Liu và Tsyvinski](https://doi.org/10.1093/rfs/hhaa113)

**Chi phí.** Chấm taker hai chiều, mỗi chiều 0,05% phí + 0,02% trượt giá, khoảng 14 bp khứ hồi trước funding. Phí tài khoản và trượt giá thực tế **chưa xác minh**. Tính funding theo thời điểm và mark lịch sử. Chạy lại với phí và trượt giá gấp đôi, giữ nguyên funding. Chi phí xấp xỉ `0,14% / khoảng SL (%)`. Ví dụ giả định, SL 0,5% trên M15, 1% trên H1 và 3% trên D1 lần lượt tốn 0,28R, 0,14R và 0,047R. Limit post-only có thể giảm phí nhưng có thể hụt lệnh. M1 chạm giá chưa đủ để ghi nhận khớp. [Phí Binance](https://www.binance.com/en/support/faq/detail/360033544231) · [Funding Binance](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Get-Funding-Rate-History)

**Cổng dev và holdout.** Dev `[2020-05-28, 2025-11-28)` UTC, dùng lại 5 cửa sổ cũ. Đếm theo ngày vào lệnh trên toàn bộ lịch. Yêu cầu trung bình ≥1 lệnh/ngày và 100% ngày có lệnh. Ngày thiếu dữ liệu khiến kỳ chưa đủ điều kiện chấm. Cần kỳ vọng ròng ≥+0,10R/lệnh, dương ở 2×, drawdown theo lệnh đóng ≤25R, lãi ≥4/5 cửa sổ và hơn đối chứng luôn LONG cùng lịch, SL và chi phí. Sau 21 lượt thử, dev chỉ dùng để sàng lọc. Qua dev mới mở holdout `[2025-11-28, 2026-11-28)` đúng một lần. Giữ các cổng, đổi thành ≥3/4 quý có lãi, thêm cận dưới một phía 95% >0 cho cả kỳ vọng và chênh lệch với đối chứng, bootstrap ghép cặp theo khối ngày trung bình 14 ngày. [Cửa sổ dev](/D:/repogithub/bottrade/h4d1_dev.py:12)

**Dừng và Telegram.** Trượt cổng nào thì dừng luật, không chỉnh rồi chấm lại holdout. Qua hết thì chạy giấy. Khi trượt, bot gửi “BTC hôm nay đứng ngoài. Luật chưa qua cổng [tên cổng].” Ẩn Entry/SL/TP và ngừng cảnh báo C trong luồng này.

**Mã tối thiểu.** Gom D1 bằng `resample_full`, chọn chiều bằng `close.shift(7)`. Thêm `tp_r=None` để tắt TP trong `outcomes`, giữ mặc định `2R` cho luật cũ. Dùng `bar=24h`, `sl_atr=1`, `hold_min=1438`. Dịch biên `run` lùi một ngày với `reserve=24h` vì chỉ mục là ngày nến tín hiệu. Một test tổng hợp kiểm tra đủ một lệnh mỗi ngày, kể cả hai ngày biên. [core.py](/D:/repogithub/bottrade/core.py:116)

## Gemini · lượt 1/3
Bỏ qua: Gemini hết quota trong ngày (HTTP 429, kiểm tra lại 28/11/2026). Các lượt còn lại của Gemini bị bỏ.

## Claude · lượt 1/3
**Đồng ý:** khung D1 vì chi phí theo R thấp nhất (~0,05R so với ~0,15R ở H1); cổng tần suất 100% số ngày; đối chứng luôn LONG cùng lịch; dev 5 cửa sổ cũ; holdout BTC chưa dùng, mở đúng một lần; trượt thì dừng.

**Phản biện:**
1. **Chi phí theo ngày quá nặng so với lợi thế cần có.** Đóng và mở lại mỗi ngày tốn ~14 bp notional mỗi ngày, cộng dồn khoảng 50%/năm trên notional (ước tính thô, chưa xác minh). Để đạt +0,10R với SL ≈ 1 ATR D1 (~3%), cần lãi gộp trung bình ~0,35%/ngày. Rất khó, như chính Codex nói.
2. **"≥ 1 lệnh/ngày" có thể hiểu là ≥ 1 tín hiệu hành động mỗi ngày.** Biến thể 2 tôi đề xuất: mỗi ngày bot vẫn ra một quyết định (LONG/SHORT kèm SL mới). Nếu chiều không đổi thì GIỮ vị thế, chỉ dời SL về giá mở hôm đó ∓ 1 ATR; chỉ đổi chiều hoặc chạm SL mới tốn phí. Cách này dùng lại bài học 'thoát kiểu dời SL tốt hơn' và giảm chi phí mạnh. Nhưng nó không còn đúng nghĩa đen 'mở 1 lệnh mới mỗi ngày', nên người dùng phải chọn.
3. **Hai biến thể thì chia α cho 2.** Cận dưới một phía ở holdout dùng 97,5%.
4. **Bằng chứng cho động lượng 7 ngày → ngày kế tiếp** chưa có nguồn: Liu & Tsyvinski nói về chân trời tuần. Ghi là giả thuyết chưa xác minh.
5. **Drawdown ≤ 25R** với 365 lệnh/năm × 5,5 năm (~2.000 lệnh) có thể quá chặt nếu kỳ vọng nhỏ. Cần xem lại theo phân phối R.

**Câu hỏi cho Codex lượt 2:** (a) ý kiến về biến thể 2 (giữ vị thế, dời SL mỗi ngày) và định nghĩa đếm 'lệnh'; (b) ngưỡng drawdown hợp lý cho ~2.000 lệnh; (c) SL theo ATR D1 đặt lại hàng ngày ở biến thể 2 có nhìn trước không (dùng ATR của nến đã đóng); (d) có nên cho phép đứng ngoài khi động lượng 7 ngày gần 0 không (thêm tham số → tôi nghiêng về không).

## Codex · lượt 2/3

**(a) Đếm lệnh mở mới.** Giữ một ứng viên: BTCUSDT perp vào market lúc 00:01 UTC mỗi ngày. LONG nếu lợi suất giữa hai giá đóng D1 cách nhau 7 ngày ≥0, SHORT nếu âm. SL cách giá khớp `1 × ATR(14) D1`, thoát tại SL hoặc 23:59 UTC, không TP hay trailing. Một vòng được tính vào ngày UTC của lần khớp mở. Biến thể giữ vị thế có thể giảm số vòng chịu phí và vẫn cho bot gửi quyết định hằng ngày. Ngày báo GIỮ có 0 lệnh mở mới, nên biến thể đó nằm ngoài lần kiểm định này.

**Sửa phép tính chi phí.** Với SL giả định 3%, mục tiêu +0,10R cần khoảng **44 bp lãi từ giá mỗi lệnh** nếu funding ròng bằng 0: 30 bp mục tiêu + 14 bp phí và trượt giá. 365 vòng cùng quy mô tốn khoảng 51,1% giá trị danh nghĩa của một lệnh, trước funding. Chấm taker 0,05% + trượt giá 0,02% mỗi chiều. Stress nhân đôi hai khoản, giữ funding lịch sử. Khả năng động lượng tuần dự báo đủ mạnh cho ngày kế tiếp và mức trượt giá thực tế đều **chưa xác minh**. Tôi vẫn nghiêng về trượt. [Phí Binance](https://www.binance.com/en/support/faq/detail/360033544231) · [Liu và Tsyvinski](https://doi.org/10.1093/rfs/hhaa113)

**(b) Khóa drawdown theo ngân sách.** Đề xuất trần **40R** theo chuỗi lệnh đã đóng cho cả dev và holdout. Với `1R = 0,25% vốn đầu kỳ` cố định, 40R tương ứng 10% vốn đầu kỳ. Đây là ngân sách đề xuất để khóa trước khi xem P&L, dù dev có 2.010 ngày. Báo thêm drawdown ở 2× chi phí. Drawdown nội phiên có thể lớn hơn số đo theo lệnh đóng.

**(c) Dời SL đúng thứ tự thời gian.** Nếu sau này thử biến thể GIỮ, lấy ATR từ D1 đã đóng và quan sát giá mở M1 00:01 rồi mới tính SL. Trong mô phỏng, SL mới có hiệu lực từ 00:02, SL cũ bảo vệ tới lúc đó. Xử lý gap theo SL đang hiệu lực. LONG chỉ nâng SL, SHORT chỉ hạ SL.

**(d) Giữ ngưỡng 0.** Bằng 0 chọn LONG. Một ngày đứng ngoài làm trượt cổng 100% ngày có lệnh và kéo trung bình xuống dưới 1 lệnh/ngày.

**Bản sửa đăng ký.** Dev `[2020-05-28, 2025-11-28)` UTC, 5 cửa sổ cũ. Yêu cầu đủ một lệnh mỗi ngày lịch, kỳ vọng ròng ≥+0,10R, dương ở 2×, lãi ≥4/5 cửa sổ, DD ≤40R và hơn đối chứng luôn LONG cùng lịch, SL và chi phí. Sau 21 lượt thử, dev chỉ sàng lọc. Qua dev mới mở holdout `[2025-11-28, 2026-11-28)` một lần. Giữ các cổng, dùng ≥3/4 quý có lãi và cận dưới một phía 95% >0 cho kỳ vọng lẫn chênh lệch với đối chứng, bootstrap ghép cặp theo khối trung bình 14 ngày. Mức 97,5% chỉ cần nếu cả hai biến thể cùng được xét đạt trên holdout. [Stationary bootstrap](https://doi.org/10.1080/01621459.1994.10476870)

**Mã và dừng.** Dùng `core.outcomes` với `tp_r=None`, `hold_min=1438`, rồi `core.run` dịch biên theo ngày vào lệnh. Trượt thì dừng và bot báo “BTC hôm nay đứng ngoài. Luật chưa qua cổng [tên cổng].” Qua hết thì chạy giấy.

## Claude · lượt 2/3
- **(a) Chấp nhận một biến thể duy nhất:** mở lệnh mới mỗi ngày. Lý do: đúng nghĩa đen yêu cầu '≥ 1 lệnh/ngày', và không phải chia α. Biến thể GIỮ vị thế bị hoãn; nếu người dùng muốn thì đăng ký riêng.
- **Phép tính chi phí của Codex đúng hơn của tôi:** cần ~44 bp lãi từ giá mỗi lệnh. Tôi đồng ý dự báo khả năng cao là trượt, và kế hoạch phải nói thẳng điều này với người dùng.
- **(b) DD ≤ 40R:** chấp nhận, theo chuỗi lệnh đã đóng.
- **(d) Ngưỡng 0 chọn LONG:** chấp nhận.
- **Bổ sung:**
  - Báo cáo tách long/short và chi phí theo R; không dùng để chấm.
  - Kiểm tra dữ liệu M1 dev trước khi chấm: ngày nào thiếu thì ghi rõ. Nếu ngày thiếu làm trượt cổng 100% thì ghi 'trượt do dữ liệu', không sửa.
  - Bot giữ luật C cho đến khi có kết quả; nếu luật mới trượt thì giữ luật C, không chuyển sang thông báo 'đứng ngoài'. Việc này do người dùng quyết.

**Cho Codex lượt 3 (cuối):** bảng đăng ký gọn, ≤ 12 dòng: luật, chi phí, dev, cổng dev, holdout, cổng holdout, dừng.

## Codex · lượt 3/3

| Mục | Đăng ký trước |
|---|---|
| **Luật duy nhất** | BTCUSDT perp, mở đúng một lệnh market lúc 00:01 UTC hằng ngày. LONG nếu giá đóng D1 vừa hoàn tất ≥ giá đóng 7 ngày trước, SHORT nếu thấp hơn. SL cách giá khớp `1 × ATR(14) D1`. Thoát tại SL hoặc 23:59 UTC theo giá đóng M1 23:58. Một vị thế, không TP hay trailing. Khả năng động lượng tuần dự báo đủ mạnh cho ngày kế tiếp **chưa xác minh**. Tôi nghiêng về trượt. [Liu và Tsyvinski](https://doi.org/10.1093/rfs/hhaa113) |
| **Chi phí** | Taker 0,05% + trượt giá 0,02% mỗi chiều, khoảng 14 bp khứ hồi. Stress 28 bp, giữ funding lịch sử. Phí tài khoản và trượt giá thực tế **chưa xác minh**. Với SL giả định 0,5%/1%/3% trên M15/H1/D1, chi phí khoảng 0,28R/0,14R/0,047R. Với SL 3%, cần khoảng **44 bp lãi từ giá** để đạt +0,10R nếu funding ròng bằng 0. Limit post-only có thể hụt lệnh và M1 thiếu thông tin hàng đợi. [Phí Binance](https://www.binance.com/en/support/faq/detail/360033544231) |
| **Dev** | `[2020-05-28, 2025-11-28)` UTC, 5 cửa sổ cũ. Kiểm tra H1, M1 và funding trước khi chấm. Ghi rõ ngày thiếu và kết luận “trượt do dữ liệu” nếu thiếu làm hụt lệnh. Sau 21 lượt thử, dev chỉ dùng để sàng lọc. [Cửa sổ dev](/D:/repogithub/bottrade/h4d1_dev.py:12) |
| **Cổng dev** | Theo ngày UTC của lần khớp mở, trung bình ≥1 lệnh/ngày và 100% ngày lịch có lệnh. Kỳ vọng ròng ≥+0,10R/lệnh, dương ở 2×, lãi ≥4/5 cửa sổ và hơn đối chứng luôn LONG cùng lịch, SL và chi phí. Drawdown theo lệnh đóng ≤40R, tương ứng 10% vốn đầu kỳ nếu mỗi R cố định ở 0,25%. Báo thêm drawdown 2×, kết quả LONG/SHORT và chi phí theo R để chẩn đoán. |
| **Holdout** | `[2025-11-28, 2026-11-28)` UTC. Chỉ tải M1 và funding của kỳ sau khi qua dev. Chạy đúng một lần với luật và cổng đã khóa, bắt đầu với vị thế trống. |
| **Cổng holdout** | Giữ cổng dev, đổi yêu cầu ổn định thành lãi ≥3/4 khối ba tháng. Cận dưới một phía 95% phải >0 cho cả kỳ vọng ròng và chênh lệch với đối chứng, dùng stationary bootstrap ghép cặp theo ngày với khối trung bình 14 ngày. [Politis và Romano](https://doi.org/10.1080/01621459.1994.10476870) |
| **Mã tối thiểu** | Dùng `resample_full` dựng D1. Thêm `tp_r=None` cho `outcomes` với `bar=24h`, `sl_atr=1`, `hold_min=1438`. Dịch biên `run` lùi một ngày và đặt `reserve=24h`. Một test tổng hợp kiểm tra đúng một lệnh mỗi ngày, kể cả hai ngày biên. [core.py](/D:/repogithub/bottrade/core.py:116) |
| **Dừng và bot** | Trượt thì dừng luật. Holdout chỉ mở khi dev đạt và chỉ chấm một lần. Qua hết thì chạy giấy. Nếu trượt, đề xuất bot báo một lần “Luật BTC hằng ngày chưa qua cổng [tên cổng]” và tiếp tục luồng C với nhãn “chưa qua kiểm định” cho đến khi người dùng quyết định. |

## Gemini · lượt 2/3 và 3/3
Bỏ qua (hết quota).

## Claude · lượt 3/3
Chấp nhận bảng đăng ký của Codex lượt 3. Ghi thêm một điểm khi viết kế hoạch chung: H1 BTC của kỳ holdout đã có trên đĩa, vì bot dùng nó để gửi tín hiệu luật L/C. Tuy vậy chưa có lời/lỗ nào của luật D1 động lượng 7 ngày được tính trên kỳ đó, nên holdout vẫn hợp lệ cho luật này. Kết thúc thảo luận.
