# Lecture 7: Client-Centric Session Proxy Simulator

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

Bài tập thuộc **chương 7 (Lecture 07)**. Xây dựng proxy nằm giữa client và 3 server bản sao S1, S2, S3. Proxy theo dõi V_read và V_write để đảm bảo Monotonic Reads và Read-Your-Writes.

**Đề bài đã giao:**

- **Lab Assignment Title:** Client-Centric Session Proxy Simulator
- **Language / Stack:** Python, Java, or Go
- **Architecture & Core Technical Task:** Client proxy between client apps and 3 replicated stores (S1, S2, S3) tracking session vectors (V_read, V_write).
- **Key Deliverables:** Proxy & replica simulator code, stale-replica recovery trace, design report.

**Yêu cầu chi tiết trong bài giảng:**

1. Proxy tracks client session vectors V_read, V_write.
2. Implement Monotonic Reads and Read-Your-Writes enforcement logic.
3. Simulate network delay/divergence across replicas S1, S2, S3.
4. Verify proxy stalls/fetches write sets when client routes to stale replica.

**Tiêu chí chấm:**

- Session Vector Tracking & Validation Logic (40%): Correct tracking and comparison of client V_read and V_write vectors.
- Monotonic Reads & Read-Your-Writes Enforcement (30%): Proxy enforces both session guarantees across replica switches.
- Stale Replica Write-Set Fetching & Recovery (20%): Proxy stalls and fetches missing write sets when routed to stale replica.
- Code Documentation & Design Report (10%): Clean code comments and clear explanation of session guarantee behavior.

## Các file

| File | Nội dung |
|---|---|
| [lecture7.py](lecture7.py) | Mã nguồn |
| [lecture7.docx](lecture7.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture7
python lecture7.py
```

## Ảnh chụp màn hình

Kết quả chạy lecture7.py:

![Kết quả chạy Lecture 7](images/lecture7_1.png)
