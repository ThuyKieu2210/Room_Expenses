# SOFTWARE REQUIREMENTS SPECIFICATION (SRS)
## Đề tài: Quản lý và phân tích chi phí sinh hoạt phòng trọ

**Phiên bản:** 1.0  
**Nền tảng:** Website  
**Ngôn ngữ lập trình:** Python  
**Backend:** Flask  
**Frontend:** HTML, CSS, JavaScript, Bootstrap  
**Cơ sở dữ liệu:** MySQL  
**Thư viện xử lý dữ liệu:** NumPy, Pandas  
**Thư viện biểu đồ:** Matplotlib  
**Giao tiếp mạng:** HTTP, REST API, JSON

---

# 1. TỔNG QUAN ĐỀ TÀI

## 1.1. Mục đích

Xây dựng ứng dụng Website hỗ trợ quản lý các khoản chi phí sinh hoạt trong phòng trọ, phân chia chi phí cho từng thành viên, theo dõi tình trạng thanh toán và phân tích sự biến động chi phí theo thời gian.

Ứng dụng giúp giảm thao tác tính toán thủ công, hạn chế sai sót khi chia tiền và cung cấp thông tin trực quan để người quản lý theo dõi tình hình chi tiêu.

## 1.2. Vấn đề cần giải quyết

Các vấn đề thực tế mà ứng dụng hướng tới:

- Chi phí tiền phòng, điện, nước và Internet được ghi chép rời rạc.
- Việc tính tiền mỗi thành viên dễ sai khi chia số tiền không tròn.
- Khó theo dõi người đã đóng, chưa đóng hoặc mới đóng một phần.
- Khó tra cứu hóa đơn và lịch sử chi phí của những tháng trước.
- Khó nhận biết khoản chi nào chiếm tỷ trọng lớn hoặc tăng bất thường.

## 1.3. Đối tượng sử dụng

**Người quản lý phòng trọ:** quản lý thành viên, ghi nhận chi phí, lập hóa đơn, chia tiền, theo dõi thanh toán và xem thống kê.

Trong phiên bản đầu, hệ thống chỉ cần một vai trò quản lý và quản lý một phòng trọ. Đăng nhập, phân quyền nhiều tài khoản và quản lý nhiều phòng được xem là chức năng mở rộng.

## 1.4. Phạm vi hệ thống

### Trong phạm vi

1. Quản lý thành viên.
2. Quản lý chi phí theo tháng.
3. Quản lý hóa đơn tháng.
4. Tính và lưu số tiền mỗi thành viên phải đóng.
5. Theo dõi thanh toán và công nợ.
6. Thống kê, phân tích dữ liệu chi phí.
7. Vẽ biểu đồ bằng Matplotlib.
8. Tra cứu lịch sử.
9. Xuất dữ liệu báo cáo.
10. Xây dựng HTTP API để truyền dữ liệu giữa trình duyệt và máy chủ.
11. Lưu trữ dữ liệu bằng MySQL.

### Ngoài phạm vi phiên bản đầu

- Thanh toán trực tuyến qua ngân hàng hoặc ví điện tử.
- Tự động đọc công tơ điện, nước.
- Gửi SMS, email hoặc thông báo đẩy.
- Ứng dụng Mobile độc lập.
- Quản lý nhiều phòng hoặc nhiều tòa nhà.
- Phân quyền nhiều người dùng.
- Dự đoán chi phí bằng mô hình Machine Learning.

---

# 2. QUY ƯỚC NGHIỆP VỤ

Các quy tắc sau là đề xuất để thống nhất cách xử lý giữa giao diện, Backend và cơ sở dữ liệu.

## 2.1. Quản lý tháng

- Mỗi hóa đơn thuộc một tháng, biểu diễn bằng ngày đầu tháng, ví dụ `2026-10-01`.
- Một phòng chỉ có một hóa đơn chính thức cho mỗi tháng trong phiên bản đầu.
- Hóa đơn có thể ở trạng thái Nháp, Đã chốt hoặc Đã hủy.
- Hóa đơn Nháp được phép sửa các khoản chi.
- Hóa đơn Đã chốt không được sửa trực tiếp các khoản chi hoặc phân bổ tiền.
- Nếu cần sửa hóa đơn đã chốt, phải thực hiện thao tác mở khóa hoặc điều chỉnh có kiểm soát.
- Hóa đơn Đã hủy vẫn được giữ lịch sử, không xóa vật lý.

## 2.2. Các loại chi phí

Các loại mặc định:

- Tiền phòng.
- Tiền điện.
- Tiền nước.
- Internet.
- Chi phí khác.

Người dùng có thể thêm ghi chú cho mỗi khoản chi.

## 2.3. Quy tắc chia tiền

Phiên bản đầu sử dụng phương pháp chia đều cho các thành viên đủ điều kiện.

Công thức:

Tổng chi phí tháng:

`T = Tiền phòng + Tiền điện + Tiền nước + Internet + Chi phí khác`

Tiền phải đóng của mỗi thành viên:

`Tiền phải đóng = Tổng chi phí / Số thành viên được tính phí`

Quy tắc làm tròn:

- Tiền sử dụng đơn vị đồng Việt Nam.
- Tổng số tiền phân bổ phải bằng chính xác tổng hóa đơn.
- Nếu chia không hết, phần chênh lệch do làm tròn được phân bổ lần lượt cho các thành viên theo thứ tự mã thành viên tăng dần.
- Khi đã chốt hóa đơn, số tiền phân bổ được lưu lại, không tự thay đổi khi danh sách thành viên thay đổi ở các tháng sau.

## 2.4. Thành viên vào hoặc rời phòng giữa tháng

Phiên bản đầu chỉ hỗ trợ ngày vào và ngày rời phòng để lưu lịch sử.

Quy tắc đề xuất: thành viên được tính phí nếu khoảng thời gian ở giao với tháng lập hóa đơn. Chi phí vẫn chia đều cho những thành viên đủ điều kiện, không tự động tính theo số ngày ở.

Nếu cần tính theo ngày ở, phải bổ sung phương pháp chia theo tỷ lệ ngày và quy tắc xử lý các khoản tiền riêng biệt. Không tự áp dụng cách tính này khi chưa được thống nhất.

## 2.5. Quy tắc thanh toán

- Một thành viên có thể thanh toán nhiều lần.
- Tổng tiền đã đóng bằng tổng các giao dịch thanh toán hợp lệ.
- Số tiền còn thiếu = Số tiền phải đóng − Tổng tiền đã đóng.
- Chưa thanh toán: tổng tiền đã đóng bằng 0.
- Thanh toán một phần: tổng tiền đã đóng lớn hơn 0 nhưng nhỏ hơn số tiền phải đóng.
- Đã thanh toán: tổng tiền đã đóng bằng số tiền phải đóng.
- Không cho phép thanh toán số tiền âm.
- Không cho phép thanh toán vượt số tiền còn thiếu trong phiên bản đầu.
- Không cho phép sửa hoặc xóa giao dịch đã ghi nhận nếu việc đó làm sai lịch sử mà không có cơ chế kiểm soát.

## 2.6. Quy tắc thống kê

- Chỉ sử dụng hóa đơn đã chốt để lập báo cáo chính thức.
- Hóa đơn Nháp và Đã hủy không được tính vào tổng chi phí chính thức.
- Tháng chưa có dữ liệu phải hiển thị trạng thái chưa có dữ liệu, không tự gán chi phí bằng một số liệu giả.
- Khi tháng trước bằng 0, không tính tỷ lệ tăng trưởng bằng phép chia cho 0.
- Tổng chi phí trên biểu đồ phải khớp dữ liệu hóa đơn đã chốt.

---

# 3. CẤU TRÚC GIAO DIỆN

## 3.1. Bố cục tổng thể

Giao diện sử dụng Sidebar bên trái và khu vực nội dung chính bên phải.

### Sidebar

- Logo và tên ứng dụng.
- Tổng quan.
- Thành viên.
- Chi phí.
- Hóa đơn và chia tiền.
- Thanh toán.
- Thống kê.
- Lịch sử.
- Cài đặt.

### Header

- Tiêu đề trang hiện tại.
- Bộ chọn tháng khi cần thiết.
- Nút thao tác chính của trang.
- Thông tin người quản lý nếu có đăng nhập.

### Khu vực nội dung

- Thẻ thông tin tổng hợp.
- Biểu mẫu nhập liệu.
- Bảng dữ liệu.
- Bộ lọc và tìm kiếm.
- Biểu đồ hoặc báo cáo.
- Thông báo thành công, lỗi và trạng thái tải dữ liệu.

## 3.2. Nguyên tắc thiết kế UI/UX

- Ngôn ngữ hiển thị: tiếng Việt.
- Đơn vị tiền tệ: VND, định dạng ví dụ `1.250.000 đ`.
- Ngày tháng: `dd/MM/yyyy`.
- Tháng báo cáo: `MM/yyyy`.
- Giao diện ưu tiên Desktop nhưng có thể co giãn trên màn hình nhỏ.
- Không hiển thị quá nhiều thông tin trong cùng một khu vực.
- Các thao tác nguy hiểm như xóa dữ liệu cần xác nhận.
- Trạng thái được thể hiện bằng nhãn chữ, không chỉ bằng màu sắc.
- Bảng dữ liệu có thông báo khi chưa có dữ liệu.
- Biểu mẫu phải hiển thị lỗi ngay gần trường nhập liệu liên quan.

---

# 4. ĐẶC TẢ CHI TIẾT TỪNG MÀN HÌNH

## UI-01. Màn hình Tổng quan

### Mục tiêu

Giúp người quản lý nắm được tình hình chi phí của tháng đang chọn mà không cần mở từng chức năng.

### Thành phần giao diện

**A. Thanh tiêu đề**

- Tiêu đề: Tổng quan chi phí.
- Bộ chọn tháng.
- Nút Xem hóa đơn.
- Nút Thêm khoản chi.

**B. Các thẻ thông tin**

1. Tổng chi phí tháng.
2. Số thành viên được tính phí.
3. Chi phí bình quân mỗi thành viên.
4. Tổng số tiền còn phải thu.

**C. Biểu đồ**

- Biểu đồ cột: tổng chi phí theo tháng.
- Biểu đồ tròn: tỷ trọng từng loại chi phí.
- Có thể chọn khoảng thời gian thống kê.

**D. Bảng chi phí gần đây**

Các cột:

- Ngày cập nhật.
- Tháng áp dụng.
- Loại chi phí.
- Số tiền.
- Trạng thái hóa đơn.
- Thao tác xem chi tiết.

**E. Khu vực cảnh báo**

- Chưa có hóa đơn tháng.
- Hóa đơn chưa chốt.
- Còn thành viên chưa thanh toán đủ.
- Chi phí tháng này tăng so với tháng trước.

### Quy tắc hiển thị

- Nếu tháng chưa có dữ liệu, các thẻ thông tin hiển thị `—` hoặc 0 theo đúng ý nghĩa của chỉ số.
- Không vẽ biểu đồ giả khi không có dữ liệu.
- Không hiển thị tỷ lệ tăng giảm khi tháng trước bằng 0.
- Nếu chưa có hóa đơn đã chốt, phải phân biệt dữ liệu Nháp với số liệu chính thức.

---

## UI-02. Màn hình Quản lý thành viên

### Mục tiêu

Quản lý danh sách người ở trọ và thời gian tham gia của từng người.

### Thành phần giao diện

- Tiêu đề: Quản lý thành viên.
- Nút Thêm thành viên.
- Ô tìm kiếm theo tên hoặc số điện thoại.
- Bộ lọc trạng thái đang ở/đã rời phòng.
- Bảng danh sách.
- Hộp thoại thêm hoặc sửa thành viên.

### Các cột của bảng

| Cột | Nội dung |
|---|---|
| Mã thành viên | Mã định danh |
| Họ và tên | Tên thành viên |
| Số điện thoại | Thông tin liên hệ |
| Ngày vào ở | Ngày bắt đầu |
| Ngày rời phòng | Có thể để trống |
| Trạng thái | Đang ở/Đã rời phòng |
| Thao tác | Xem/Sửa/Ghi nhận rời phòng |

### Form thêm thành viên

- Họ và tên: bắt buộc.
- Số điện thoại: tùy chọn; nếu nhập thì kiểm tra định dạng cơ bản.
- Ngày vào ở: bắt buộc.
- Ngày rời phòng: không bắt buộc.

### Validation

- Không cho phép họ tên trống.
- Ngày rời phòng không được trước ngày vào ở.
- Không xóa cứng thành viên đã có dữ liệu hóa đơn hoặc thanh toán.
- Không cho phép thay đổi ngày vào/ra làm sai lịch sử của hóa đơn đã chốt mà không có cảnh báo.
- Hiển thị lỗi tại trường nhập liệu.

### Trạng thái giao diện

- Loading: đang tải danh sách.
- Empty: chưa có thành viên.
- Success: thêm hoặc sửa thành công.
- Error: lỗi kết nối hoặc dữ liệu không hợp lệ.

---

## UI-03. Màn hình Quản lý chi phí

### Mục tiêu

Nhập và quản lý các khoản chi phí sinh hoạt theo tháng.

### Thành phần giao diện

**A. Bộ lọc**

- Tháng áp dụng.
- Loại chi phí.
- Trạng thái hóa đơn.
- Từ khóa ghi chú.

**B. Thẻ tổng hợp**

- Tổng chi phí tháng.
- Số khoản chi.
- Khoản chi lớn nhất.

**C. Bảng danh sách khoản chi**

| Cột | Nội dung |
|---|---|
| Tháng | Tháng áp dụng |
| Loại chi phí | Tiền phòng/Điện/Nước/Internet/Khác |
| Số tiền | Số tiền khoản chi |
| Chỉ số cũ | Chỉ áp dụng cho điện/nước |
| Chỉ số mới | Chỉ áp dụng cho điện/nước |
| Đơn giá | Chỉ áp dụng khi có tính theo mức sử dụng |
| Ghi chú | Nội dung bổ sung |
| Thao tác | Sửa/Xóa/Xem |

**D. Nút thao tác**

- Thêm khoản chi.
- Lưu.
- Hủy.
- Xem hóa đơn tháng.
- Chốt hóa đơn nếu đủ điều kiện.

### Form thêm khoản chi

Các trường:

1. Tháng áp dụng.
2. Loại chi phí.
3. Số tiền.
4. Chỉ số cũ, nếu có.
5. Chỉ số mới, nếu có.
6. Đơn giá, nếu có.
7. Ghi chú.

### Quy tắc nghiệp vụ

- Số tiền không được âm.
- Loại chi phí bắt buộc chọn.
- Tháng áp dụng bắt buộc chọn.
- Nếu nhập chỉ số mới và cũ, chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ.
- Khi nhập đủ chỉ số và đơn giá, hệ thống có thể đề xuất số tiền tính được.
- Người dùng phải xác nhận số tiền trước khi lưu nếu có sự khác biệt giữa tiền tính tự động và tiền nhập thủ công.
- Không cho sửa khoản chi thuộc hóa đơn đã chốt nếu chưa mở khóa hoặc điều chỉnh hóa đơn.

### Trạng thái

- Chưa có khoản chi.
- Đang tải dữ liệu.
- Đã lưu thành công.
- Dữ liệu không hợp lệ.
- Không thể sửa vì hóa đơn đã chốt.

---

## UI-04. Màn hình Hóa đơn và Chia tiền

### Mục tiêu

Tổng hợp chi phí tháng, phân bổ số tiền phải đóng cho từng thành viên và chốt hóa đơn.

### Thành phần giao diện

**A. Thông tin hóa đơn**

- Tháng lập hóa đơn.
- Tổng chi phí.
- Số thành viên được tính phí.
- Trạng thái Nháp/Đã chốt/Đã hủy.

**B. Chi tiết khoản chi**

| Loại chi phí | Số tiền |
|---|---:|
| Tiền phòng | Tổng tiền phòng |
| Điện | Tổng tiền điện |
| Nước | Tổng tiền nước |
| Internet | Tổng tiền Internet |
| Khác | Tổng chi phí khác |
| Tổng cộng | Tổng hóa đơn |

**C. Cách chia tiền**

Phiên bản đầu chỉ cần phương án Chia đều.

Có thể thiết kế sẵn khu vực lựa chọn phương pháp chia để mở rộng sau này.

**D. Bảng phân bổ**

| Thành viên | Số tiền phải đóng | Đã đóng | Còn thiếu | Trạng thái |
|---|---:|---:|---:|---|
| Tên thành viên | Số tiền | Số tiền | Số tiền | Trạng thái |

**E. Nút thao tác**

- Tính tiền.
- Xem trước phân bổ.
- Chốt hóa đơn.
- In/Xuất báo cáo.
- Mở khóa hoặc điều chỉnh hóa đơn nếu được phép.

### Quy tắc nghiệp vụ

- Chỉ tính thành viên đủ điều kiện theo quy tắc đã xác định.
- Không chia tiền nếu số thành viên bằng 0.
- Không cho chốt hóa đơn khi chưa có khoản chi hợp lệ hoặc chưa có thành viên được tính phí.
- Tổng tiền phân bổ phải bằng tổng hóa đơn.
- Khi chốt hóa đơn, lưu số tiền phải đóng của từng thành viên.
- Không tự tính lại hóa đơn đã chốt khi thành viên hoặc chi phí thay đổi.
- Khi hóa đơn đã có thanh toán, việc hủy hoặc điều chỉnh phải được kiểm soát để không làm sai lịch sử.

### Xử lý trường hợp chia không hết

Ví dụ tổng tiền 1.000.000đ chia cho 3 thành viên:

- Thành viên A: 333.334đ.
- Thành viên B: 333.333đ.
- Thành viên C: 333.333đ.

Tổng phân bổ bằng 1.000.000đ.

---

## UI-05. Màn hình Thanh toán

### Mục tiêu

Theo dõi tình trạng đóng tiền của từng thành viên trong từng tháng.

### Thành phần giao diện

- Bộ lọc tháng.
- Bộ lọc trạng thái.
- Ô tìm kiếm thành viên.
- Tổng số tiền phải thu.
- Tổng số tiền đã thu.
- Tổng số tiền còn thiếu.
- Bảng thanh toán.

### Các cột của bảng

| Cột | Nội dung |
|---|---|
| Thành viên | Tên người đóng |
| Tháng | Tháng hóa đơn |
| Phải đóng | Số tiền đã phân bổ |
| Đã đóng | Tổng giao dịch hợp lệ |
| Còn thiếu | Phải đóng trừ đã đóng |
| Trạng thái | Chưa đóng/Một phần/Đã đóng |
| Thao tác | Ghi nhận thanh toán/Lịch sử |

### Form ghi nhận thanh toán

- Thành viên và hóa đơn.
- Số tiền phải đóng.
- Số tiền đã đóng.
- Số tiền còn thiếu.
- Số tiền thanh toán lần này.
- Ngày thanh toán.
- Ghi chú.

### Quy tắc

- Số tiền thanh toán phải lớn hơn 0.
- Không được lớn hơn số tiền còn thiếu trong phiên bản đầu.
- Ngày thanh toán không được bỏ trống.
- Sau khi ghi nhận, hệ thống cập nhật số tiền đã đóng và còn thiếu.
- Nếu thanh toán thành công, cập nhật trạng thái tương ứng.
- Nếu API lỗi, không hiển thị thành công và không tạo giao dịch trùng khi người dùng thử lại.

### Lịch sử thanh toán

Hiển thị từng giao dịch riêng biệt, bao gồm thời gian, số tiền, ghi chú và mã giao dịch.

---

## UI-06. Màn hình Thống kê và Phân tích

### Mục tiêu

Phân tích sự thay đổi của chi phí sinh hoạt và thể hiện dữ liệu bằng biểu đồ.

### Bộ lọc

- Năm.
- Khoảng thời gian.
- Tháng cụ thể.
- Loại chi phí.

### Thẻ chỉ số

1. Tổng chi phí trong kỳ.
2. Chi phí bình quân mỗi tháng có dữ liệu.
3. Chi phí bình quân mỗi thành viên.
4. Khoản chi lớn nhất.
5. Tỷ lệ tăng hoặc giảm so với kỳ trước.

### Biểu đồ 1 — Chi phí theo tháng

- Loại: biểu đồ cột.
- Trục X: tháng.
- Trục Y: tổng chi phí (VND).
- Mục đích: so sánh tổng chi phí giữa các tháng.

### Biểu đồ 2 — Cơ cấu chi phí

- Loại: biểu đồ tròn.
- Dữ liệu: tổng tiền phòng, điện, nước, Internet và chi phí khác trong tháng.
- Nhãn: loại chi phí, số tiền và tỷ lệ phần trăm.
- Không vẽ biểu đồ tròn khi tổng chi phí bằng 0.

### Biểu đồ 3 — Xu hướng chi phí

- Loại: biểu đồ đường.
- Trục X: tháng.
- Trục Y: tổng chi phí.
- Mục đích: nhận biết xu hướng tăng hoặc giảm qua thời gian.

### Nội dung phân tích

Hệ thống hiển thị các nhận xét định lượng dựa trên dữ liệu:

- Khoản chi chiếm tỷ trọng cao nhất.
- Tháng có tổng chi phí cao nhất.
- Chênh lệch chi phí giữa hai tháng liên tiếp.
- Tỷ lệ tăng hoặc giảm.
- Chi phí trung bình mỗi tháng trong khoảng thời gian có dữ liệu.

Không đưa ra kết luận về nguyên nhân tăng chi phí nếu hệ thống không có dữ liệu để chứng minh nguyên nhân đó.

### Công nghệ

- Pandas: đọc, lọc, nhóm và tổng hợp dữ liệu.
- NumPy: tính các chỉ số thống kê và độ biến động.
- Matplotlib: vẽ biểu đồ.
- Flask: cung cấp dữ liệu thống kê và ảnh biểu đồ cho giao diện.

---

## UI-07. Màn hình Lịch sử

### Mục tiêu

Tra cứu lại hóa đơn, khoản chi và thanh toán đã phát sinh.

### Thành phần

- Bộ lọc từ tháng đến tháng.
- Bộ lọc loại chi phí.
- Bộ lọc trạng thái hóa đơn.
- Ô tìm kiếm.
- Bảng danh sách hóa đơn.
- Nút xem chi tiết.
- Nút xuất CSV hoặc Excel.

### Quy tắc

- Chỉ hiển thị dữ liệu thuộc khoảng thời gian được chọn.
- Hóa đơn đã hủy phải có nhãn rõ ràng.
- Không xóa lịch sử chỉ vì thành viên đã rời phòng.
- Dữ liệu xuất phải khớp bộ lọc hiện tại.
- Nếu không có kết quả, hiển thị thông báo và cho phép xóa bộ lọc.

---

## UI-08. Màn hình Cài đặt

### Mục tiêu

Quản lý các thông tin cơ bản của phòng trọ.

### Các trường

- Tên phòng.
- Địa chỉ, nếu cần.
- Tiền phòng mặc định.
- Các loại chi phí mặc định.
- Quy tắc chia tiền mặc định.
- Định dạng ngày và tiền tệ.

### Quy tắc

- Thay đổi cấu hình mặc định không tự sửa các hóa đơn đã chốt.
- Thay đổi tiền phòng mặc định chỉ áp dụng cho hóa đơn mới hoặc hóa đơn Nháp được cập nhật theo quy tắc đã thống nhất.

---

# 5. ĐẶC TẢ HTTP API

API được xây dựng bằng Flask, sử dụng JSON để trao đổi dữ liệu.

## 5.1. Danh sách endpoint

| Method | Endpoint | Mục đích |
|---|---|---|
| GET | `/api/members` | Lấy danh sách thành viên |
| POST | `/api/members` | Thêm thành viên |
| PUT | `/api/members/{id}` | Sửa thành viên |
| GET | `/api/expenses?month=YYYY-MM` | Lấy chi phí theo tháng |
| POST | `/api/expenses` | Thêm khoản chi |
| PUT | `/api/expenses/{id}` | Sửa khoản chi |
| DELETE | `/api/expenses/{id}` | Xóa khoản chi hợp lệ |
| GET | `/api/bills?month=YYYY-MM` | Lấy hóa đơn tháng |
| POST | `/api/bills` | Tạo hóa đơn tháng |
| POST | `/api/bills/{id}/calculate` | Tính và lưu phân bổ |
| POST | `/api/bills/{id}/finalize` | Chốt hóa đơn |
| GET | `/api/bills/{id}/allocations` | Lấy danh sách phân bổ |
| POST | `/api/payments` | Ghi nhận thanh toán |
| GET | `/api/payments?month=YYYY-MM` | Lấy lịch sử thanh toán |
| GET | `/api/statistics?year=YYYY` | Lấy số liệu thống kê |
| GET | `/api/charts/monthly.png?year=YYYY` | Trả ảnh biểu đồ |

## 5.2. Định dạng request

Ví dụ thêm khoản chi:

```json
{
  "bill_id": 1,
  "category": "electricity",
  "amount": 450000,
  "note": "Tiền điện tháng 10"
}
```

Backend cần:

1. Kiểm tra dữ liệu đầu vào.
2. Kiểm tra hóa đơn tồn tại.
3. Kiểm tra hóa đơn chưa chốt.
4. Kiểm tra loại chi phí và số tiền.
5. Lưu dữ liệu trong transaction khi có nhiều thao tác liên quan.
6. Trả về kết quả bằng JSON.

## 5.3. Định dạng response

Ví dụ thành công:

```json
{
  "success": true,
  "message": "Thêm khoản chi thành công",
  "data": {
    "expense_id": 12,
    "amount": 450000
  }
}
```

Ví dụ lỗi:

```json
{
  "success": false,
  "message": "Số tiền không hợp lệ",
  "errors": {
    "amount": "Số tiền phải lớn hơn hoặc bằng 0"
  }
}
```

## 5.4. Mã trạng thái HTTP

- `200 OK`: truy vấn hoặc cập nhật thành công.
- `201 Created`: tạo dữ liệu thành công.
- `400 Bad Request`: dữ liệu đầu vào không hợp lệ.
- `404 Not Found`: không tìm thấy tài nguyên.
- `409 Conflict`: xung đột dữ liệu hoặc trạng thái.
- `500 Internal Server Error`: lỗi máy chủ.

Không trả lỗi cơ sở dữ liệu thô cho người dùng. Chi tiết lỗi kỹ thuật nên được ghi log ở Backend.

---

# 6. ĐẶC TẢ CƠ SỞ DỮ LIỆU

## 6.1. Bảng `members`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| member_id | INT | PK, AUTO_INCREMENT |
| full_name | VARCHAR(100) | NOT NULL |
| phone | VARCHAR(20) | NULL |
| move_in_date | DATE | NOT NULL |
| move_out_date | DATE | NULL |
| created_at | DATETIME | NOT NULL |

## 6.2. Bảng `monthly_bills`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| bill_id | INT | PK, AUTO_INCREMENT |
| billing_month | DATE | NOT NULL, UNIQUE |
| total_amount | DECIMAL(12,2) | NOT NULL |
| status | VARCHAR(20) | NOT NULL |
| created_at | DATETIME | NOT NULL |
| finalized_at | DATETIME | NULL |

## 6.3. Bảng `expenses`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| expense_id | INT | PK, AUTO_INCREMENT |
| bill_id | INT | FK, NOT NULL |
| category | VARCHAR(30) | NOT NULL |
| amount | DECIMAL(12,2) | NOT NULL |
| old_reading | DECIMAL(12,2) | NULL |
| new_reading | DECIMAL(12,2) | NULL |
| unit_price | DECIMAL(12,2) | NULL |
| note | VARCHAR(255) | NULL |
| created_at | DATETIME | NOT NULL |

## 6.4. Bảng `bill_allocations`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| allocation_id | INT | PK, AUTO_INCREMENT |
| bill_id | INT | FK, NOT NULL |
| member_id | INT | FK, NOT NULL |
| amount_due | DECIMAL(12,2) | NOT NULL |

Tạo ràng buộc UNIQUE trên `(bill_id, member_id)` để mỗi thành viên chỉ có một khoản phân bổ cho một hóa đơn.

## 6.5. Bảng `payments`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| payment_id | INT | PK, AUTO_INCREMENT |
| allocation_id | INT | FK, NOT NULL |
| amount_paid | DECIMAL(12,2) | NOT NULL |
| payment_date | DATETIME | NOT NULL |
| note | VARCHAR(255) | NULL |

## 6.6. Quy tắc dữ liệu

- Sử dụng khóa ngoại để bảo đảm quan hệ dữ liệu.
- Sử dụng `DECIMAL` để lưu tiền.
- Dùng truy vấn tham số khi thao tác với MySQL.
- Tạo transaction khi chốt hóa đơn và tạo các khoản phân bổ.
- Khi cập nhật tổng hóa đơn, kiểm tra sự nhất quán với chi tiết khoản chi.
- Không dùng số liệu giả cố định để tạo biểu đồ chính thức.
- Không xóa dữ liệu lịch sử có liên quan đến hóa đơn đã chốt.

---

# 7. YÊU CẦU SỬ DỤNG THƯ VIỆN

## Python

Xử lý nghiệp vụ, kiểm tra dữ liệu, chia tiền và điều phối các thành phần.

## NumPy

Sử dụng trong các phép tính thống kê, trung bình, độ lệch chuẩn và biến động dữ liệu.

## Pandas

Sử dụng để đọc dữ liệu thành bảng, lọc theo tháng, nhóm theo loại chi phí và tổng hợp dữ liệu.

## Matplotlib

Tạo biểu đồ cột, tròn và đường từ dữ liệu thực tế trong MySQL.

## Flask

Xây dựng các trang Website và API.

## MySQL

Lưu trữ dữ liệu có cấu trúc, bảo đảm tính nhất quán.

## JavaScript và Bootstrap

Xây dựng tương tác giao diện, gửi yêu cầu API, hiển thị bảng và thông báo.

---

# 8. YÊU CẦU PHI CHỨC NĂNG

## 8.1. Hiệu năng

- Các thao tác thông thường phải phản hồi trong thời gian phù hợp với môi trường thử nghiệm.
- Tránh truy vấn lặp không cần thiết.
- Có phân trang khi dữ liệu tăng lớn.

## 8.2. Bảo mật

- Dùng truy vấn tham số để tránh SQL injection.
- Không hiển thị mật khẩu MySQL hoặc thông tin kết nối ở Frontend.
- Kiểm tra dữ liệu ở cả Frontend và Backend.
- Nếu bổ sung đăng nhập, cần kiểm soát quyền truy cập và bảo vệ các endpoint thay đổi dữ liệu.
- Dùng HTTPS khi triển khai trên môi trường thực tế.

## 8.3. Tính toàn vẹn

- Tổng phân bổ phải bằng tổng hóa đơn.
- Không ghi nhận thanh toán âm hoặc vượt mức quy định.
- Không tự thay đổi dữ liệu hóa đơn đã chốt.
- Các thao tác liên quan đến nhiều bảng phải bảo đảm transaction.

## 8.4. Khả năng sử dụng

- Giao diện tiếng Việt.
- Hiển thị lỗi gần trường nhập liệu.
- Có trạng thái loading, empty, success và error.
- Có hộp thoại xác nhận khi xóa hoặc thực hiện thao tác ảnh hưởng đến hóa đơn.

---

# 9. KẾ HOẠCH KIỂM THỬ

## Nhóm 1 — Thành viên

- Thêm thành viên hợp lệ.
- Bỏ trống họ tên.
- Ngày rời phòng trước ngày vào ở.
- Sửa thành viên đã có lịch sử hóa đơn.

## Nhóm 2 — Chi phí

- Thêm từng loại chi phí.
- Nhập số tiền âm.
- Nhập số tiền bằng 0.
- Nhập chỉ số mới nhỏ hơn chỉ số cũ.
- Thêm khoản chi vào hóa đơn đã chốt.
- Tạo hóa đơn trùng tháng.

## Nhóm 3 — Chia tiền

- Một thành viên.
- Hai thành viên.
- Ba thành viên với số tiền không chia hết.
- Không có thành viên đủ điều kiện.
- Tổng hóa đơn bằng 0.
- Thay đổi danh sách thành viên sau khi hóa đơn đã chốt.

## Nhóm 4 — Thanh toán

- Thanh toán toàn bộ.
- Thanh toán một phần.
- Thanh toán bằng 0 hoặc số âm.
- Thanh toán vượt số tiền còn thiếu.
- Ghi nhận nhiều lần thanh toán.
- API lỗi khi ghi nhận thanh toán.

## Nhóm 5 — Thống kê

- Tháng có dữ liệu.
- Tháng chưa có dữ liệu.
- Tháng trước bằng 0.
- Có nhiều loại chi phí.
- So sánh tổng chi phí trên biểu đồ với tổng hóa đơn.
- Lọc dữ liệu theo khoảng thời gian.

## Nhóm 6 — HTTP API và mạng

- GET dữ liệu thành công.
- POST dữ liệu hợp lệ.
- POST dữ liệu sai định dạng.
- Gọi tài nguyên không tồn tại.
- Server không truy cập được MySQL.
- Client mất kết nối hoặc nhận phản hồi lỗi.
- Gửi lại request sau khi timeout, bảo đảm không tạo giao dịch trùng ngoài ý muốn.

---

# 10. TIÊU CHÍ NGHIỆM THU

Đề tài được xem là hoàn thành khi:

1. Quản lý được thành viên và chi phí theo tháng.
2. Tạo được hóa đơn và chia tiền chính xác.
3. Theo dõi được số tiền phải đóng, đã đóng và còn thiếu.
4. Lưu và truy vấn được dữ liệu từ MySQL.
5. Sử dụng Pandas và NumPy trong xử lý dữ liệu thực tế.
6. Vẽ được ít nhất ba loại biểu đồ bằng Matplotlib.
7. Website gọi và nhận kết quả từ HTTP API.
8. Có thể kiểm tra request, response và mã trạng thái HTTP bằng Postman.
9. Xử lý được các trường hợp dữ liệu không hợp lệ và lỗi cơ bản.
10. Có tài liệu mô tả yêu cầu, sơ đồ dữ liệu, giao diện, API, kiểm thử và hướng dẫn chạy ứng dụng.

---

# 11. THỨ TỰ TRIỂN KHAI

1. Hoàn thiện sơ đồ cơ sở dữ liệu và quy tắc nghiệp vụ.
2. Xây dựng kết nối Python với MySQL.
3. Hoàn thiện chức năng quản lý thành viên và chi phí.
4. Xây dựng hóa đơn và chức năng chia tiền.
5. Hoàn thiện thanh toán và công nợ.
6. Xây dựng API và kiểm thử bằng Postman.
7. Tích hợp Pandas, NumPy và Matplotlib.
8. Hoàn thiện giao diện tổng quan và báo cáo.
9. Kiểm thử tổng thể, sửa lỗi và chuẩn bị báo cáo.

**Nguyên tắc triển khai:** ưu tiên tính chính xác của dữ liệu và nghiệp vụ trước, sau đó mới tối ưu giao diện và bổ sung chức năng mở rộng.

---

# 12. CÁC ĐIỂM CẦN XÁC NHẬN TRƯỚC KHI CODE

Các nội dung dưới đây chưa được đề bài gốc quy định, vì vậy cần được thống nhất trước khi triển khai:

1. Có bắt buộc đăng nhập hay không?
2. Chỉ quản lý một phòng hay nhiều phòng?
3. Thành viên chuyển vào hoặc rời phòng giữa tháng có tính theo ngày ở không?
4. Có cho phép chỉnh sửa hóa đơn sau khi chốt không?
5. Có bắt buộc xuất Excel hay chỉ cần xem báo cáo trên Website?
6. Phần truyền thông mạng có yêu cầu chạy Client và Server trên hai máy khác nhau không?
7. Giảng viên có yêu cầu định dạng cụ thể đối với báo cáo, sơ đồ UML hoặc API không?

Các câu hỏi này ảnh hưởng trực tiếp đến cấu trúc cơ sở dữ liệu, kiến trúc và khối lượng công việc. Nên chốt trước khi bắt đầu lập trình để tránh phải sửa lại nhiều phần sau này.
