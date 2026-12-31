# Lecture 2: Communication & Naming Lab (RPC / DNS)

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

Bài tập thuộc **chương 2 (Lecture 02)**. Cài đặt client stub và server stub cho RPC, kiểm chứng bằng vết của lời gọi. Bài chọn hướng RPC stub, và dùng RPC này cho một mini-DHT để minh họa phân giải tên kiểu lặp và kiểu đệ quy.

**Đề bài đã giao:**

- **Lab Assignment Title:** Communication & Naming Lab (RPC / DNS)
- **Language / Stack:** Python / C / Linux CLI (dig, BIND)
- **Architecture & Core Technical Task:** Configure a basic RPC client-server stub or test DNS hierarchical zone and record resolution.
- **Key Deliverables:** RPC stub or DNS zone config, query trace output, short verification summary.

**Tiêu chí chấm:**

- RPC Stub / DNS Zone Configuration (40%): Correctly configured RPC marshaling stub or DNS resource records (A, NS, CNAME).
- Resolution & Query Trace Verification (40%): Demonstrated iterative/recursive resolution or end-to-end RPC call trace.
- Short Lab Summary (20%): Concise explanation of naming/communication behavior observed.

## Các file

| File | Nội dung |
|---|---|
| [lecture2.py](lecture2.py) | Mã nguồn |
| [lecture2.docx](lecture2.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
| [images](images) | Ảnh chụp màn hình khi chạy |

## Cài đặt

Cần Python 3.10 trở lên.

```
git clone https://github.com/dccuongrare/attendance-midterm-lab-cac-he-thong-phan-tan.git
cd attendance-midterm-lab-cac-he-thong-phan-tan
```

Bài này chỉ dùng thư viện chuẩn của Python, không cần cài thêm gì.

## Chạy chương trình

```
cd lecture2
python lecture2.py
```

Cổng cần trống: 5004, 5005, 5012, 5020, 5028, 5036, 6012.

## Ảnh chụp màn hình

Kết quả chạy lecture2.py (phần 1):

![Kết quả chạy Lecture 2](images/lecture2_1.png)

Kết quả chạy lecture2.py (phần 2):

![Kết quả chạy Lecture 2](images/lecture2_2.png)
