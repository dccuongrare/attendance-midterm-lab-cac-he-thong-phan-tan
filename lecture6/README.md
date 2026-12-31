# Lecture 6: Quorum-Based Key-Value Store (Voting Rules)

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

Bài tập thuộc **chương 6 (Lecture 06)**. Cài đặt và kiểm chứng hai bất đẳng thức quorum của Gifford trên một kho key-value, với nhiều cấu hình đọc, ghi và khi server hỏng dần.

**Đề bài đã giao:**

- **Lab Assignment Title:** Quorum-Based Key-Value Store (Voting Rules)
- **Language / Stack:** Python, Java, or Go
- **Architecture & Core Technical Task:** Implement and validate Gifford's quorum inequalities (NR + NW > N and NW > N/2) across simulated read/write configs.
- **Key Deliverables:** Quorum validator script, read-heavy vs. balanced test cases, console trace.

**Tiêu chí chấm:**

- Gifford Quorum Inequality Validation (45%): Correct enforcement of NR + NW > N and NW > N/2 overlap rules.
- Read/Write Configuration Tests (35%): Demonstrates read-heavy, write-heavy, and crash-tolerance scenarios.
- Documentation & Trace Output (20%): Clear console output and concise explanation of quorum trade-offs.

## Các file

| File | Nội dung |
|---|---|
| [lecture6.py](lecture6.py) | Mã nguồn |
| [lecture6.docx](lecture6.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture6
python lecture6.py
```

## Ảnh chụp màn hình

Kết quả chạy lecture6.py (phần 1):

![Kết quả chạy Lecture 6](images/lecture6_1.png)

Kết quả chạy lecture6.py (phần 2):

![Kết quả chạy Lecture 6](images/lecture6_2.png)

Kết quả chạy lecture6.py (phần 3):

![Kết quả chạy Lecture 6](images/lecture6_3.png)
