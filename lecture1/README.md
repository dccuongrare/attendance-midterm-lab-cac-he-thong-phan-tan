# Lecture 1: Client-Server Form-Validation Split Layout

## Thông tin

| Mục | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Môn học phần | INT1405 - Hệ thống Phân tán |
| Họ tên sinh viên | Đỗ Cao Cường |
| Mã sinh viên | N23DCCN007 |
| Email trường | n23dccn007@student.ptithcm.edu.vn |
| Nhóm bài tập | Chuyên cần (Group 1 - Attendance Labs) |

## Mô tả bài tập

Bài tập thuộc **chương 1 (Lecture 01)**. Thiết kế form đăng ký theo kiến trúc client-server. Việc kiểm tra dữ liệu nhập được chuyển sang trình duyệt để người dùng không phải chờ độ trễ mạng WAN, còn máy chủ vẫn kiểm tra lại.

**Đề bài đã giao:**

- **Lab Assignment Title:** Client-Server Form-Validation Split Layout
- **Language / Stack:** Architecture / Web (JS + HTTP)
- **Architecture & Core Technical Task:** Design a client-server split architecture offloading input validation to the client to hide WAN latency.
- **Key Deliverables:** Architecture diagram, latency-hiding rationale, client/server interface split.

**Tiêu chí chấm:**

- Architecture & Latency-Hiding Rationale (40%): Clear justification of client-side validation to minimize synchronous RTTs.
- Client-Server Split & Interface Design (35%): Well-defined boundary between client validation and server authoritative checks.
- Edge-Case & Security Considerations (25%): Addresses server-side re-validation to prevent client tampering.

## Các file

| File | Nội dung |
|---|---|
| [lecture1.py](lecture1.py) | Mã nguồn |
| [lecture1.docx](lecture1.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
| [images](images) | Ảnh chụp màn hình khi chạy |

## Cài đặt

Cần Python 3.10 trở lên.

```
git clone https://github.com/dccuongrare/attendance-midterm-lab-cac-he-thong-phan-tan.git
cd attendance-midterm-lab-cac-he-thong-phan-tan
pip install -r requirements.txt
```

## Chạy chương trình

```
cd lecture1
python lecture1.py
```

Mở http://127.0.0.1:8000 trên trình duyệt, rồi thử:

- Username `abc`, email `sai`: trang báo lỗi ngay, không gửi request.
- Username `cuongdo`, email `cuong@example.com`: sau khoảng 2 giây máy chủ báo đăng ký thành công.

Nhấn Ctrl+C để dừng.

Cổng cần trống: 8000.

## Ảnh chụp màn hình

Nhập đúng: máy chủ xác nhận sau khoảng 2 giây:

![Nhập đúng: máy chủ xác nhận sau khoảng 2 giây](images/lecture1_web_hop_le.png)

Nhập sai: trình duyệt báo lỗi ngay, không gửi request:

![Nhập sai: trình duyệt báo lỗi ngay, không gửi request](images/lecture1_web_khong_hop_le.png)
