# Thảo luận 12: thêm futures long/short có đòn bẩy (28/11/2026)

Codex 3/3 lượt, Gemini 0/3 (hết quota trong ngày), Claude 3/3. Kế hoạch chung ở PLAN.md mục 19.

## Codex · lượt 1/3
**Đề xuất đăng ký 8 luật** gồm 4 spot/ETF ở mục 19 và 4 futures long/short. Chấm ở **1×**, mô phỏng **2×**, stress **3×**. Phase A thêm ETH perp. ES, NQ, GC chờ dữ liệu từng kỳ hạn. [PLAN.md](D:/repogithub/bottrade/PLAN.md:779)

### 1. Một luật cho mỗi hợp đồng

- **ETHUSDT USDⓈ-M** — cuối Chủ nhật UTC, long nếu lợi suất giá perp 28 ngày dương, short nếu âm, bằng 0 thì tiền mặt.
- **ES** — đóng phiên cuối tuần CME, long trên SMA100 phiên, short dưới, bằng thì tiền mặt.
- **NQ** — đóng phiên cuối tuần CME, long/short theo dấu lợi suất 63 phiên, bằng 0 thì tiền mặt.
- **GC** — giá đóng D1 vượt đỉnh hoặc thủng đáy 55 phiên trước thì long/short. Thoát long dưới đáy 20 phiên trước, thoát short trên đỉnh 20 phiên trước. Ưu tiên đảo chiều khi phá kênh 55 phiên theo hướng ngược.

Khớp ETH lúc 00:01 UTC ngày kế, CME tại mở phiên kế. Hiệu quả **chưa xác minh**. Khóa ETH vì có lịch sử từ 11/2019. Hoãn SOL và giới hạn kết luận ở ETH để tránh suy rộng từ coin còn niêm yết. XAUUSDT ra mắt 05/01/2026, sau mốc dev. [ETH](https://www.binance.com/en/support/announcement/detail/360036964392) · [XAU](https://www.binance.com/en/support/announcement/detail/ecf7318c0d434c339e80878588e700d0)

### 2. Dữ liệu và roll

Binance Vision D1/M1, REST funding và mark M1. Lưu bản gốc, SHA-256 và kiểm tra độ phủ. [Vision](https://github.com/binance/binance-public-data) · [REST](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data)

CME dùng Databento theo kỳ hạn, có tín dụng thử. Nguồn miễn phí đủ độ phủ **chưa xác minh**. Gộp M1 theo phiên CME. Nối tỷ lệ tiến bằng hai giá đóng phiên trước roll để tính tín hiệu. Khớp và tính P&L trên giá gốc, tính phí/trượt cả hai chân. ES/NQ theo lịch roll CME. GC dùng tháng chẵn, roll 5 phiên trước mốc First Position/First Notice sớm hơn. [Databento](https://databento.com/pricing/) · [Phiên](https://databento.com/docs/schemas/ohlcv) · [Roll ES/NQ](https://www.cmegroup.com/trading/equity-index/rolldates.html) · [Lịch GC](https://www.cmegroup.com/markets/metals/precious/gold/calendar)

SPY/QQQ/GLD chỉ dùng thăm dò tín hiệu. Basis, cổ tức và lệch giờ có thể đổi tín hiệu. [CME](https://www.cmegroup.com/content/dam/cmegroup/education/files/understanding-stock-index-futures.pdf) · [GLD](https://www.spdrgoldshares.com/usa/gld/)

### 3. Đòn bẩy

Đặt trần `|notional|/NAV` lúc mở, đảo hoặc roll. Chạy lại NAV từng mức. Binance dùng isolated, kiểm tra ký quỹ ban đầu và duy trì theo bậc, mark M1 bất lợi, funding đúng kỳ và phí thanh lý. CME hạch toán settlement, áp ký quỹ qua đêm và stress gap. Dùng hợp đồng phân số để chuẩn hóa 1×, làm tròn xuống theo vốn tài khoản khi kiểm tra khả thi. Báo drawdown và số lần vi phạm ký quỹ. Phí tài khoản và độ phủ ký quỹ lịch sử **chưa xác minh**. [Binance](https://www.binance.com/en/support/faq/detail/b3c689c1f50a44cabb3a84e663b81d93) · [CME](https://www.cmegroup.com/solutions/risk-management/margin-services/historical-margins.html)

### 4. Cổng và dừng

Dev ETH từ 2020, CME từ 2018. Holdout **[28/11/2024, 28/11/2026)** nếu chưa dùng để chọn luật, nếu đã dùng thì khóa holdout forward. Giữ cổng mục 19. Chỉ đếm vòng thoát/đảo theo tín hiệu. Đối chứng futures là long cuốn kỳ hạn, khóa tỷ trọng ban đầu theo phơi nhiễm tuyệt đối bình quân dev. Bootstrap một phía, khối trung bình 20 phiên, **p ≤ 0,00625**, tính cả mã dừng. Mỗi mã chạy dev một lần, qua cổng và được duyệt mới mở holdout một lần. Thiếu mẫu hoặc trượt thì dừng. Qua holdout mới chạy giấy. [Bootstrap](https://doi.org/10.1080/01621459.1994.10476870)

### 5. Code tối thiểu

Dùng `data.py`/`carry.py` cho mark và funding. Thêm bộ đọc CSV kỳ hạn và một vòng NAV D1 theo `voltarget.py`. Một kiểm tra tổng hợp cho khớp phiên sau, roll và funding. Lượt này chỉ đọc repo.

## Gemini · lượt 1/3
Bỏ qua: Gemini hết quota trong ngày (HTTP 429, kiểm tra lại 28/11/2026). Các lượt còn lại của Gemini bị bỏ.

## Claude · lượt 1/3
**Đồng ý:** chấm ở 1×, 2× là mô phỏng báo cáo, 3× là stress; isolated margin; ETH là perp duy nhất (lịch sử từ 11/2019); XAUUSDT bị loại; CME chờ dữ liệu theo kỳ hạn; tín hiệu trên chuỗi nối, khớp và P&L trên giá gốc của hợp đồng đang giữ; Bonferroni tính cả mã dừng.

**Phản biện:**
1. **ES và NQ gần như cùng một phép thử.** Hai chỉ số tương quan cao (con số chưa xác minh), và luật ES (SMA100) trùng nửa long với luật SPY spot ở mục 19. Đề xuất bỏ NQ: còn 7 luật, p ≤ 0,05/7 ≈ 0,0071. Giữ ES vì nó kiểm tra phần mới là nhánh short.
2. **Đối chứng của luật long/short:** luật luôn có vị thế nên |phơi nhiễm| bình quân ≈ 1, tức đối chứng = long 100% cuốn kỳ hạn. Như vậy cổng 'drawdown ≤ đối chứng' và 'Δ > 0' trả lời đúng câu hỏi: short có giúp gì hơn chỉ giữ long không. Đồng ý, nhưng ghi rõ trong đăng ký.
3. **Nhánh short trên crypto:** ở BTC (J/K/L) long tốt hơn short. Không thêm cổng riêng, nhưng báo cáo P&L tách theo chiều long/short để thấy short có đóng góp không (không dùng để chấm).
4. **Đòn bẩy:** liquidation ở isolated 3× xảy ra khi giá đi ngược khoảng 30% (xấp xỉ, trước phí và ký quỹ duy trì, chưa xác minh); ETH với tín hiệu tuần có thể gặp cú như vậy. Báo cáo: số lần bị thanh lý, NAV thấp nhất, drawdown ở 1×/2×/3×. Nếu 2× có lần thanh lý ở dev thì ghi 'không dùng được ở 2×' dù 1× đạt.
5. **Dữ liệu CME:** Databento có phí (tín dụng thử) → người dùng tự tạo tài khoản và key, giống Tiingo. CME vào giai đoạn B.

**Câu hỏi cho Codex lượt 2:** (a) đồng ý bỏ NQ không? (b) GC 55/20 long/short dev 2018–2024: ước lượng số vòng có đủ 12 không (chỉ từ định nghĩa)? (c) ETH perp dev từ 2020 có trùng tập holdout/dev nào đã dùng không (BTC perp đã dùng, ETH chưa)? (d) mức phí và funding giả định cho ETH perp và ES/GC.

## Codex · lượt 2/3

**(a) Giữ NQ.** Người dùng yêu cầu cả ES, NQ và GC. Giữ SMA100 tuần cho ES và động lượng 63 phiên chấm cuối tuần cho NQ. ES và SPY dùng cùng ngưỡng SMA100, còn mức tương quan ES–NQ **chưa xác minh**. Bonferroni vẫn áp dụng khi các phép thử phụ thuộc nhau. Khóa **8 luật, p ≤ 0,00625**, kể cả mã thiếu dữ liệu hoặc dừng sớm. [Romano và cộng sự](https://home.uchicago.edu/amshaikh/webfiles/consonance.pdf) · [PLAN.md](D:/repogithub/bottrade/PLAN.md:779)

**(b) GC đủ 12 vòng hay chưa: chưa xác minh.** Dev từ 01/01/2018 đến 28/11/2024 dài gần 6,9 năm. Cần trung bình một vòng mỗi **6,9 tháng** để đủ 12. Kênh vào 55 phiên và thoát 20 phiên không ấn định thời gian giữ. Một xu hướng kéo dài có thể giữ vị thế qua nhiều kỳ roll. Sau khi khóa luật, chỉ đếm vòng đóng hoặc đảo theo tín hiệu. Dưới 12 ở dev hoặc dưới 4 ở holdout thì dừng vì thiếu mẫu.

**(c) ETH trùng lịch với BTC.** Dev ETH từ 01/01/2020 giao với dev BTC J/K/L từ 28/05/2020 đến 28/11/2024. Năm đầu holdout ETH còn trùng năm cuối dev J/K/L. Phase 0 cũng từng đếm tín hiệu BTC đến trước 28/05/2026. Trong mã, báo cáo và cache hiện có, tôi chỉ thấy đề xuất thử ETH/SOL. Việc chạy ngoài repo **chưa xác minh**. Giữ holdout ETH **[28/11/2024, 28/11/2026)** nếu dữ liệu ETH kỳ đó chưa được dùng để chọn luật. Nếu đã dùng, khóa kỳ forward. [Dev J/K/L](D:/repogithub/bottrade/h4d1_dev.py:12) · [Phase 0](D:/repogithub/bottrade/reports/phase0.md:4) · [Manifest](D:/repogithub/bottrade/reports/data_manifest.md)

**(d) Chi phí cơ sở đề xuất.**

- **ETH perp** — 0,05% taker + 0,02% trượt mỗi chiều. Mức taker lấy theo ví dụ Binance, còn trượt và phí tài khoản **chưa xác minh**. Funding lấy từng bản ghi `fundingTime`, tính `−q × markPrice × rate` với `q` có dấu. [Phí Binance](https://www.binance.com/en/support/faq/detail/360033544231) · [Funding](https://www.binance.com/en/support/faq/detail/360033525031)
- **ES/NQ/GC** — phí tham chiếu IBKR lần lượt **2,24 / 2,24 / 2,51 USD mỗi hợp đồng mỗi chiều**, cộng giả định trượt **1 tick mỗi chân**, tương ứng **12,50 / 5 / 10 USD**. Funding định kỳ bằng 0, carry đi qua giá kỳ hạn và settlement. Cú sốc ×2 áp vào phí giao dịch và trượt giá. Phí lịch sử và trượt thực tế **chưa xác minh**. [Hoa hồng](https://www.interactivebrokers.com/en/pricing/commissions-futures.php) · [CME](https://www.interactivebrokers.com/en/accounts/fees/CME.php) · [COMEX](https://www.interactivebrokers.com/en/accounts/fees/COMEX.php) · [Tick ES/NQ](https://www.cmegroup.com/articles/files/2023/cme-group-micro-e-mini-futures-and-options-webinar-slides.pdf) · [Tick GC](https://www.cmegroup.com/markets/metals/metals-product-guide)

**Bổ sung vào đăng ký.** Đối chứng long cuốn kỳ hạn lấy phơi nhiễm tuyệt đối bình quân dev, chặn ở 100%, rồi khóa tỷ trọng ban đầu. Báo số vòng và P&L từng chiều để đọc đóng góp của short. Chấm ở **1×**. Báo NAV thấp nhất, drawdown và số lần thanh lý hoặc đóng cưỡng bức ở **1×/2×/3×**. Mức 2× trượt khả thi nếu dev có thanh lý. Ngưỡng 30% **chưa xác minh**. Dùng mark M1, funding và ký quỹ theo bậc để tính ngưỡng. [Công thức Binance](https://www.binance.com/en/support/faq/detail/b3c689c1f50a44cabb3a84e663b81d93)

Đưa CME vào **Phase B**, dùng key Databento hoặc CSV từng kỳ hạn. Tái dùng loader Binance và vòng NAV D1 đã đề xuất. Lượt này chỉ đọc repo.

## Claude · lượt 2/3
- **(a) Chấp nhận giữ NQ:** người dùng đã chọn rõ ES/NQ/GC, nên bỏ NQ là quyết định của người dùng chứ không phải của thảo luận. Ghi trong kế hoạch: ES và NQ có thể cho kết quả rất giống nhau, không nên coi hai kết quả đạt là hai bằng chứng độc lập. 8 luật, p ≤ 0,00625.
- **(c) ETH trùng lịch với dev BTC:** đúng là trùng thời gian, nhưng chưa có luật nào được chấm trên giá ETH; thứ duy nhất 'rò' sang là kinh nghiệm từ BTC (ví dụ short kém). Chấp nhận holdout lịch sử, ghi rõ hạn chế này.
- **(d) Chi phí:** chấp nhận làm giả định, người dùng chốt theo tài khoản thật. Thêm: ETH perp dùng hợp đồng USDⓈ-M, funding tính đúng theo bản ghi.
- **Điểm còn mở:** người dùng chưa nói mức đòn bẩy muốn dùng; kế hoạch mặc định báo 1×/2×/3× và hỏi lại.

**Cho Codex lượt 3 (cuối):** bảng đăng ký gọn cho 4 luật futures (mã, luật, dev bắt đầu, khớp, đối chứng) và các điểm bổ sung vào cổng mục 19, ≤ 12 dòng.

## Codex · lượt 3/3

| Mã | Luật long/short | Bắt đầu dev | Khớp | Đối chứng |
|---|---|---|---|---|
| ETHUSDT USDⓈ-M | Cuối Chủ nhật UTC, lợi suất giá perp 28 ngày dương thì long, âm thì short, bằng 0 thì tiền mặt. | 01/01/2020 | 00:01 UTC ngày kế | Long perp, tính funding |
| ES | Đóng phiên cuối tuần trên SMA100 phiên thì long, dưới thì short, bằng thì tiền mặt. | 01/01/2018 | Mở phiên kế | Long cuốn kỳ hạn |
| NQ | Đóng phiên cuối tuần, lợi suất 63 phiên dương thì long, âm thì short, bằng 0 thì tiền mặt. | 01/01/2018 | Mở phiên kế | Long cuốn kỳ hạn |
| GC | Đóng D1 vượt đỉnh/thủng đáy 55 phiên trước thì long/short. Thoát long dưới đáy 20 phiên, thoát short trên đỉnh 20 phiên. Ưu tiên đảo khi phá kênh 55 phiên theo hướng ngược. | 01/01/2018 | Mở phiên kế | Long cuốn kỳ hạn |

- **Cổng mục 19.** Khóa **8 luật**, kể cả mã thiếu dữ liệu hoặc dừng. Giữ ≥12 vòng dev và ≥4 vòng holdout, chỉ đếm thoát/đảo theo tín hiệu. Đối chứng futures khóa tỷ trọng ban đầu theo phơi nhiễm tuyệt đối bình quân dev, tối đa 100%. Holdout **[28/11/2024, 28/11/2026)**, chuyển sang kỳ forward nếu dữ liệu kỳ này đã ảnh hưởng việc chọn luật. ETH trùng lịch nghiên cứu BTC. Diễn giải kết quả ES/NQ có thể phụ thuộc nhau, mức tương quan **chưa xác minh**. Bootstrap một phía, khối trung bình 20 phiên, **p ≤ 0,00625**. Dev một lần, đạt và được duyệt mới mở holdout một lần. Thiếu mẫu hoặc trượt thì dừng, qua holdout mới chạy giấy. [Mục 19](D:/repogithub/bottrade/PLAN.md:779) · [Bootstrap](https://doi.org/10.1080/01621459.1994.10476870)
- **Đòn bẩy và chi phí.** Chấm **1×**, mô phỏng **2×**, stress **3×**. Báo P&L từng chiều, NAV đáy, maxDD và số lần thanh lý/đóng cưỡng bức. 2× trượt khả thi nếu dev có thanh lý. ETH dùng isolated, mark M1, funding từng bản ghi và ký quỹ theo bậc. CME dùng settlement, ký quỹ qua đêm và số hợp đồng nguyên khi kiểm tra khả thi. Giả định mỗi chiều ETH **0,05% + 0,02% trượt**, ES/NQ/GC **2,24/2,24/2,51 USD mỗi hợp đồng + 1 tick**. Cổng ×2 nhân phí và trượt giá. Phí tài khoản, trượt thực tế và độ phủ ký quỹ **chưa xác minh**. Mức đòn bẩy giao dịch chờ người dùng chốt. [Binance](https://www.binance.com/en/support/faq/detail/360033544231) · [IBKR](https://www.interactivebrokers.com/en/pricing/commissions-futures.php) · [COMEX](https://www.interactivebrokers.com/en/accounts/fees/COMEX.php)
- **Dữ liệu và code.** Phase A thêm ETH perp. Phase B thêm CME qua Databento hoặc CSV từng kỳ hạn. Nguồn miễn phí đủ độ phủ **chưa xác minh**. Nối tỷ lệ tiến cho tín hiệu, dùng giá gốc cho khớp và P&L. ES/NQ roll theo lịch CME, GC roll trước 5 phiên tính từ mốc First Position/First Notice sớm hơn. Tái dùng loader Binance, thêm bộ đọc CSV và vòng NAV D1 với một ca kiểm tra khớp, roll và funding. Lượt này chỉ đọc repo. [Databento](https://databento.com/docs/conventions/symbology) · [Roll ES/NQ](https://www.cmegroup.com/trading/equity-index/rolldates.html) · [Lịch GC](https://www.cmegroup.com/markets/metals/precious/gold/calendar)

## Gemini · lượt 2/3 và 3/3
Bỏ qua (hết quota).

## Claude · lượt 3/3
Chấp nhận bảng của Codex lượt 3. Khi viết kế hoạch chung: mức Bonferroni của mục 19 đổi từ 0,0125 (4 luật) sang 0,00625 (8 luật) cho cả 4 luật spot; bán khống không còn bị hoãn với futures; mức đòn bẩy giao dịch để người dùng chốt. Kết thúc thảo luận.
