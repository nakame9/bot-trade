# Cẩm nang phương pháp Trading và chiến lược vào lệnh

> Tài liệu tham khảo giáo dục, áp dụng có điều chỉnh cho cổ phiếu, Forex, crypto và hợp đồng tương lai. Không phải khuyến nghị đầu tư. Các thông số chỉ là điểm khởi đầu để kiểm thử, không đảm bảo lợi nhuận.

## 1. Phân loại theo thời gian giữ lệnh

| Phong cách | Giữ lệnh thường gặp | Khung phân tích | Khung vào lệnh | Phương pháp phù hợp |
|---|---|---|---|---|
| High-frequency trading (HFT) | Micro giây đến vài giây | Tick, order book | Tick | Market making, arbitrage tự động |
| Scalping | Vài giây–15 phút | M5–M15 | Tick, M1–M5 | VWAP, order flow, micro breakout |
| Day trading | Vài phút–trong phiên | H1–H4 | M5–M15 | ORB, pullback, VWAP, breakout |
| Swing trading | 2 ngày–vài tuần | D1–W1 | H1–H4–D1 | Trend following, breakout, mean reversion |
| Position trading | Vài tuần–vài tháng hoặc lâu hơn | W1–MN1 | D1–W1 | Trend dài hạn, momentum, macro |

M1 = 1 phút, H1 = 1 giờ, D1 = ngày, W1 = tuần, MN1 = tháng. Khung giữ lệnh và khung biểu đồ không đồng nhất; các khoảng trên có thể chồng lấn.

## 2. Các nhóm phương pháp phổ biến

| Phương pháp | Ý tưởng | Thị trường phù hợp | Điểm yếu |
|---|---|---|---|
| Trend following | Đi theo xu hướng | Xu hướng rõ | Nhiễu khi đi ngang |
| Pullback | Vào khi giá hồi trong xu hướng | Xu hướng có nhịp hồi | Hồi có thể thành đảo chiều |
| Breakout | Giao dịch khi phá vùng giá | Tích lũy trước mở rộng biến động | Phá vỡ giả |
| Breakout–Retest | Chờ kiểm tra lại vùng vừa phá | Xu hướng mới hình thành | Có thể bỏ lỡ lệnh |
| Mean reversion | Kỳ vọng giá quay về trung bình | Đi ngang | Nguy hiểm khi xu hướng mạnh |
| Range trading | Mua hỗ trợ, bán kháng cự | Biên giá ổn định | Biên bị phá |
| Momentum | Theo sức mạnh giá tương đối hoặc tuyệt đối | Biến động có động lượng | Đảo chiều đột ngột |
| Reversal | Tìm điểm đảo chiều | Xu hướng suy yếu | Bắt đỉnh đáy quá sớm |
| Price action | Đọc cấu trúc giá và nến | Nhiều trạng thái | Dễ chủ quan |
| Supply & Demand | Giao dịch tại vùng cung cầu | Xu hướng hoặc hồi giá | Vùng giá khó định nghĩa |
| SMC / ICT | Cấu trúc, thanh khoản, order block, FVG | Có cấu trúc rõ | Khái niệm thiếu chuẩn hóa, cần kiểm thử |
| Volume profile / VWAP | Phân tích giá theo khối lượng | Thị trường có dữ liệu khối lượng tốt | Chất lượng dữ liệu khác nhau |
| Order flow | Đọc giao dịch khớp và sổ lệnh | Thị trường tập trung, thanh khoản tốt | Nhiễu, yêu cầu dữ liệu |
| News / Event trading | Phản ứng với sự kiện | Biến động do tin | Gap, spread, trượt giá |
| Pairs trading | Giao dịch chênh lệch giữa hai tài sản | Quan hệ thống kê ổn định | Tương quan có thể đổ vỡ |
| Arbitrage | Khai thác chênh lệch giá | Nhiều thị trường liên kết | Phí, độ trễ, rủi ro thực thi |
| Grid trading | Đặt lệnh theo các mức giá | Đi ngang | Tích lũy vị thế khi giá chạy một chiều |
| Fundamental / Macro | Dựa trên định giá và kinh tế | Trung–dài hạn | Sai thời điểm, thay đổi luận điểm |

## 3. Scalping (giây đến phút)

| Chiến lược | Điều kiện và trigger LONG | Stop loss (SL) | Take profit (TP) / thoát |
|---|---|---|---|
| S01 EMA pullback | M5 tăng, EMA 9 trên EMA 21; M1 hồi về EMA rồi đóng nến vượt đỉnh nến tín hiệu | Dưới đáy nhịp hồi | Đỉnh gần nhất hoặc 1–2R |
| S02 VWAP bounce | Giá trên VWAP phiên, hồi về VWAP và xuất hiện nến từ chối giá thấp | Dưới đáy hồi | Đỉnh phiên gần nhất |
| S03 Micro breakout | M1 tạo vùng nén, đóng cửa trên biên với thanh khoản đủ | Dưới vùng nén hoặc đáy tín hiệu | 1–2R hoặc trailing |
| S04 Range fade | Biên M1–M5 rõ; giá chạm hỗ trợ rồi đóng lại trong biên | Ngoài hỗ trợ | Trung tâm hoặc biên đối diện |
| S05 Order flow imbalance | Tại hỗ trợ, lực bán chủ động không đẩy giá xuống thêm; giá vượt đỉnh micro swing | Dưới vùng hấp thụ | Vùng thanh khoản đối diện |
| S06 Liquidity sweep | Giá xuyên đáy ngắn hạn rồi đóng lại phía trên; xác nhận phá cấu trúc nhỏ hướng lên | Dưới đáy quét | Đỉnh nội biên |

Lưu ý: phí, spread, slippage và độ trễ có thể triệt tiêu lợi thế nhỏ. Không sử dụng order flow từ một nguồn dữ liệu như đại diện cho toàn thị trường OTC.

## 4. Day trading (trong phiên)

| Chiến lược | Điều kiện và trigger LONG | SL | TP / thoát |
|---|---|---|---|
| D01 Opening Range Breakout (ORB) | Xác định biên 15–30 phút đầu phiên; giá đóng M5 trên biên trên | Trong biên hoặc dưới retest | 2R, biên mở rộng hoặc đóng phiên |
| D02 Breakout–Retest | H1 có thiên hướng tăng; M15 phá kháng cự, hồi giữ vùng và đóng nến xác nhận | Dưới đáy retest | Kháng cự kế tiếp |
| D03 Trend pullback | H1 tạo HH/HL; M5–M15 hồi về hỗ trợ, phá đỉnh nhịp hồi | Dưới HL gần nhất | Đỉnh cũ hoặc trailing |
| D04 VWAP reclaim | Giá từ dưới vượt VWAP, kiểm tra lại và giữ phía trên | Dưới đáy reclaim | Đỉnh phiên hoặc 2R |
| D05 Bollinger mean reversion | H1 đi ngang; M15 xuyên dải dưới BB(20,2) rồi đóng lại bên trong | Dưới đáy tín hiệu | SMA20 hoặc dải trên |
| D06 RSI divergence | Giá tạo đáy thấp hơn nhưng RSI(14) tạo đáy cao hơn tại hỗ trợ; chờ phá đỉnh giữa hai đáy | Dưới đáy mới | Vùng cản gần nhất |
| D07 SMC / ICT | Quét đáy, phá swing high đã xác nhận, hồi về vùng FVG và có trigger tăng | Dưới đáy quét hoặc vùng vô hiệu | Đỉnh cũ / vùng thanh khoản đối diện |
| D08 Failed breakout | Giá phá hỗ trợ rồi nhanh chóng đóng lại trong range, vượt đỉnh nến xác nhận | Dưới đáy phá giả | Giữa range hoặc biên trên |
| D09 News reaction | Sau tin, spread bình thường hóa; giá tạo vùng tích lũy mới và phá lên | Dưới vùng tích lũy | Theo cấu trúc hoặc hết phiên |
| D10 Previous day high breakout | Giá vượt đỉnh ngày trước, đóng M15 phía trên và giữ được vùng | Dưới vùng retest | 2R hoặc trailing theo M15 |

Day trading thường đóng vị thế cuối phiên để tránh rủi ro qua đêm. Với crypto 24/7, cần định nghĩa giờ bắt đầu/kết thúc phiên và múi giờ cố định.

## 5. Swing trading (ngày đến tuần)

| Chiến lược | Điều kiện và trigger LONG | SL | TP / thoát |
|---|---|---|---|
| W01 EMA 20/50 pullback | D1 tăng, EMA20 trên EMA50; giá hồi về vùng hỗ trợ và H4 phá đỉnh hồi | Dưới đáy H4/D1 | Đỉnh cũ hoặc trailing |
| W02 Donchian breakout | D1 đóng trên đỉnh 20 phiên trước, không tính nến hiện tại | Theo ATR hoặc kênh thấp hơn | Thoát khi phá đáy 10 phiên trước |
| W03 MA crossover | SMA50 cắt lên SMA200, vào ở phiên sau hoặc retest theo quy tắc đã chọn | Theo cấu trúc hoặc ATR | Giao cắt ngược hoặc trailing |
| W04 VCP / volatility contraction | Xu hướng tăng, các nhịp điều chỉnh thu hẹp; giá đóng trên pivot | Dưới đáy vùng co hẹp | Trailing theo đáy swing |
| W05 MACD trend continuation | D1 tăng; H4 MACD cắt lên signal sau nhịp hồi, giá vượt đỉnh hồi | Dưới đáy hồi | Kháng cự D1 hoặc trailing |
| W06 Fibonacci pullback | Xác định swing tăng rõ, hồi vùng 38.2–61.8%, xác nhận bằng cấu trúc tăng | Dưới đáy vô hiệu | Đỉnh swing trước |
| W07 Double bottom | Hai đáy gần nhau tại hỗ trợ; D1/H4 đóng trên neckline | Dưới đáy thứ hai | Chiều cao mô hình chiếu từ neckline |
| W08 Range mean reversion | D1 đi ngang; giá về đáy range và xuất hiện tín hiệu tăng H4 | Ngoài đáy range | Giữa hoặc đỉnh range |
| W09 Relative strength | Chọn tài sản có hiệu suất tương đối tốt so với benchmark; vào khi phá nền giá | Dưới nền | Trailing hoặc tái xếp hạng định kỳ |
| W10 Ichimoku trend | D1 trên mây, Tenkan trên Kijun; giá hồi giữ Kijun rồi xác nhận tăng | Dưới đáy hồi / Kijun theo quy tắc | Mất Kijun hoặc cấu trúc tăng |

## 6. Position trading (tuần đến tháng hoặc lâu hơn)

| Chiến lược | Điều kiện và trigger LONG | SL / vô hiệu | Thoát |
|---|---|---|---|
| P01 Long-term trend | W1 trên MA40 tuần, MA dốc lên; phá nền nhiều tuần | Dưới nền hoặc trailing tuần | Mất xu hướng tuần |
| P02 Long-channel breakout | Giá phá đỉnh 55 phiên trước | ATR hoặc kênh thoát | Phá đáy 20 phiên trước |
| P03 Time-series momentum | Lợi suất 12 tháng dương tại ngày tái cân bằng | Giới hạn rủi ro danh mục | Tín hiệu chuyển âm |
| P04 Cross-sectional momentum | Xếp hạng sức mạnh tương đối trong danh sách tài sản đủ thanh khoản | Giới hạn trọng số và rủi ro | Tái cân bằng tháng / quý |
| P05 Fundamental + technical | Luận điểm cơ bản phù hợp, định giá theo mô hình đã chọn; giá xác nhận xu hướng W1 | Luận điểm sai hoặc mức lỗ tối đa | Đạt định giá mục tiêu / luận điểm thay đổi |
| P06 Macro trend | Luận điểm vĩ mô hỗ trợ tài sản, W1 xác nhận phá cấu trúc | Vô hiệu luận điểm hoặc stop kỹ thuật | Chế độ vĩ mô thay đổi |

## 7. Chiến lược định lượng và đa tài sản

| Chiến lược | Quy tắc mẫu | Thời gian | Rủi ro chính |
|---|---|---|---|
| Q01 Statistical pairs trading | Ước lượng spread từ hai tài sản có quan hệ ổn định; vào khi z-score vượt ±2, thoát gần 0 | Giờ–tuần | Mất đồng liên kết, hedge sai, phí vay |
| Q02 Market making | Báo giá hai chiều, điều chỉnh theo tồn kho và biến động | Tick–phút | Adverse selection, tồn kho |
| Q03 Cash-and-carry | Mua spot, bán futures tương ứng khi basis đủ bù chi phí | Ngày–tháng | Margin, đối tác, basis, funding |
| Q04 Grid | Chia vùng thành mức giá, mua thấp bán cao theo bước cố định; giới hạn tồn kho | Giờ–tuần | Xu hướng một chiều, phí |
| Q05 Volatility breakout | Vào khi giá vượt biên tham chiếu cộng k × ATR; k kiểm thử trước | Phút–tuần | Biến động giả, gap |

Các chiến lược trung lập thị trường không đồng nghĩa phi rủi ro. HFT và market making cần hạ tầng, dữ liệu, kiểm soát thực thi chuyên biệt.

## 8. Các kiểu thực thi vào lệnh

| Kiểu | Cách sử dụng | Đánh đổi |
|---|---|---|
| Market | Vào khi trigger đã xảy ra | Ưu tiên khớp, không đảm bảo giá |
| Limit | Chờ giá hồi về vùng định trước | Có thể không khớp hoặc khớp một phần |
| Stop-market | Kích hoạt khi phá mức xác định | Có thể trượt giá mạnh |
| Stop-limit | Kích hoạt limit sau khi chạm mức stop | Có thể không khớp khi giá chạy nhanh |
| Candle close | Đợi nến đóng rồi đặt lệnh | Giảm tín hiệu chưa xác nhận, vào trễ |
| Scale-in | Chia vị thế theo các trigger đã định | Tổng rủi ro phải được giới hạn |
| Retest entry | Đợi phá vùng rồi kiểm tra lại | Có thể bỏ lỡ xu hướng |

Đối với SHORT, đảo chiều các điều kiện kỹ thuật LONG khi phù hợp; không mặc định kết quả đối xứng. Short còn có rủi ro vay, squeeze, funding và giới hạn pháp lý/sàn. 

## 9. Chọn chiến lược theo trạng thái thị trường

| Trạng thái | Ưu tiên nghiên cứu | Hạn chế |
|---|---|---|
| Xu hướng tăng/giảm rõ | Pullback, trend following, momentum | Mean reversion ngược xu hướng |
| Đi ngang ổn định | Range, Bollinger mean reversion | Breakout thiếu xác nhận |
| Nén biến động | ORB, Donchian, volatility breakout | Vào trước khi có trigger nếu chưa kiểm thử |
| Biến động cao / tin tức | News reaction, giảm quy mô vị thế hoặc đứng ngoài | Đòn bẩy cao, stop quá sát |
| Thanh khoản thấp | Đứng ngoài hoặc giảm quy mô | Scalping, market order lớn |

Gợi ý nhận diện: cấu trúc HH/HL (đỉnh/đáy cao dần), LH/LL (đỉnh/đáy thấp dần), độ dốc MA, ADX(14), ATR và độ rộng Bollinger. ADX trên 25 hoặc dưới 20 là ngưỡng tham khảo, không phải quy luật chung.

## 10. Quy trình phân tích đa khung thời gian

1. Khung lớn: xác định xu hướng, vùng giá quan trọng và trạng thái thị trường.
2. Khung trung: xác định setup và mức vô hiệu.
3. Khung nhỏ: đợi trigger đã định nghĩa.
4. Tính khối lượng, phí, slippage và tỷ lệ lợi nhuận/rủi ro dự kiến.
5. Đặt lệnh và kế hoạch thoát; không nới SL tùy hứng.
6. Ghi nhật ký và đánh giá theo mẫu đủ lớn.

## 11. Quản trị rủi ro

- R là mức rủi ro dự kiến ban đầu của một lệnh. Lãi 2R nghĩa là lãi gấp hai mức rủi ro này.
- Ngân sách rủi ro = vốn tài khoản × tỷ lệ rủi ro mỗi lệnh. Có thể bắt đầu kiểm thử với 0.25–1%, không phải mức phù hợp cho mọi người.
- Khối lượng lý thuyết = ngân sách rủi ro / (khoảng cách Entry–SL × giá trị mỗi điểm trên một đơn vị + chi phí ước tính mỗi đơn vị).
- Với spot tuyến tính, giá trị mỗi điểm trên một đơn vị thường là 1; futures/Forex cần hệ số hợp đồng, pip value, quy đổi tiền tệ và quy tắc làm tròn.
- Ví dụ minh họa: vốn 10.000 USDT, rủi ro 0.5% = 50 USDT, entry 100, SL 98, bỏ qua phí: 25 đơn vị; TP 104 tương ứng 2R trước chi phí. Thực tế nên giảm khối lượng để dự phòng chi phí.
- Stop loss không đảm bảo mức lỗ tối đa khi gap, trượt giá hoặc thanh lý.
- Giới hạn tổng rủi ro của các vị thế tương quan; thiết lập ngưỡng dừng giao dịch theo ngày/tuần dựa trên kiểm thử.
- Không dùng martingale hoặc tăng đòn bẩy để gỡ lỗ. Đòn bẩy không tạo lợi thế thống kê.

## 12. Backtest và đánh giá hiệu quả

Kỳ vọng mỗi lệnh: `Expectancy = win_rate × avg_win - loss_rate × avg_loss - avg_cost` (nếu win/loss chưa trừ chi phí).

| Chỉ số | Ý nghĩa |
|---|---|
| Win rate | Tỷ lệ lệnh thắng |
| Expectancy (R) | Kỳ vọng trên mỗi lệnh theo R |
| Profit factor | Tổng lãi / trị tuyệt đối tổng lỗ |
| Max drawdown | Mức sụt giảm lớn nhất từ đỉnh vốn |
| Sharpe / Sortino | Hiệu suất điều chỉnh theo biến động / biến động giảm |
| MAE / MFE | Biến động bất lợi / có lợi lớn nhất khi giữ lệnh |
| Exposure / turnover | Thời gian chịu rủi ro / mức luân chuyển vị thế |

Quy trình: định nghĩa quy tắc khách quan → kiểm thử dữ liệu lịch sử có phí, spread, funding và slippage → tách tập train/test theo thời gian → walk-forward → paper trading → đánh giá trước khi sử dụng vốn thật. Tránh look-ahead bias, survivorship bias và overfitting. Với nến OHLC không biết trình tự chạm SL/TP trong cùng nến, dùng dữ liệu chi tiết hơn hoặc giả định bảo thủ. Không chọn chiến lược chỉ vì win rate cao.

## 13. Mẫu đặc tả chiến lược (dùng cho bot hoặc giao dịch thủ công)

```yaml
strategy_id: D02
name: Breakout Retest
market: null  # Xác định tài sản, sàn và phiên
side: long
context_timeframe: H1
entry_timeframe: M15
setup:
  trend_filter: "close_H1 > EMA50_H1"
  resistance: "highest high of previous 20 completed M15 candles before breakout"
  breakout: "M15 close > resistance"
  retest_window_bars: 5
  retest: "low <= resistance and close >= resistance"
trigger: "subsequent completed candle closes above retest candle high"
entry: "next bar open, subject to risk and execution filters"
stop_loss: "below retest low by one tick"
take_profit: "2R from actual entry"
risk_per_trade_pct: 0.5
max_open_positions: 1
exit_on_session_end: true
fees_and_slippage: required
```

Mẫu trên mang tính minh họa, chưa được backtest. Các nến sử dụng phải đã đóng; cố định resistance tại thời điểm breakout. Hủy setup nếu giá đóng dưới resistance trước trigger hoặc retest không xuất hiện trong cửa sổ quy định. Khi triển khai cần bổ sung hạn trigger, dữ liệu phiên, quy tắc gap, khối lượng tối thiểu và xử lý lệnh không khớp.

## 14. Lộ trình nghiên cứu

- Người mới: W01 (EMA pullback), D02 (breakout–retest), W02 (Donchian breakout).
- Giao dịch trong ngày: D01, D03, D04; kiểm thử riêng theo phiên.
- Giao dịch tự động: W02, Q05, D01; ưu tiên quy tắc ít chủ quan.
- Nâng cao: S05, D07, Q01–Q03; cần dữ liệu và định nghĩa chặt chẽ hơn.

Đây là thứ tự nghiên cứu gợi ý, không phải xếp hạng lợi nhuận. Không có chiến lược tốt nhất cho mọi thị trường; lựa chọn dựa vào dữ liệu, chi phí, mức drawdown chấp nhận được và khả năng thực thi.
