# Lecture 5: Two-Phase Commit (2PC) Simulator

## Thông tin

| Mục | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Môn học phần | INT1405 - Hệ thống Phân tán |
| Họ tên sinh viên | Đỗ Cao Cường |
| Mã sinh viên | N23DCCN007 |
| Email trường | n23dccn007@student.ptithcm.edu.vn |
| Nhóm bài tập | Giữa kỳ (Group 2 - Midterm Exam Labs) |

## Mô tả bài tập

Bài tập thuộc **chương 5 (Lecture 05)**. Mô phỏng giao thức cam kết hai pha với 1 Coordinator và 3 Participant qua socket. Mọi trạng thái được ghi xuống file WAL trước khi gửi, có thử phiếu ABORT và phục hồi sau khi sập.

**Đề bài đã giao:**

- **Lab Assignment Title:** Two-Phase Commit (2PC) Simulator
- **Language / Stack:** Python, Java, or Go (Sockets + WAL)
- **Architecture & Core Technical Task:** 1 Coordinator + 3 Participant socket servers with synchronous Write-Ahead Logging (WAL) and abort/reboot recovery.
- **Key Deliverables:** Coordinator & participant code, WAL log files, failure injection trace, design report.

**Yêu cầu chi tiết trong bài giảng:**

1. Architecture: 1 Coordinator socket server + 3 Participant socket servers.
2. Stable Storage: Synchronously append state changes to local WAL log files.
3. Failure Injection: Simulate a Participant voting ABORT and reboot log recovery.

**Tiêu chí chấm:**

- 2PC Protocol & State Machines (40%): Correct VOTE_REQUEST, GLOBAL_COMMIT, and GLOBAL_ABORT state transitions.
- Stable Storage Write-Ahead Logging (30%): Synchronous append of state transitions to local WAL files before sending.
- Failure Injection & Log Recovery Test (20%): Simulates participant VOTE_ABORT and crash/reboot WAL recovery.
- Design Report & Documentation (10%): Well-structured documentation explaining blocking limits and recovery.

## Các file

| File | Nội dung |
|---|---|
| [lecture5.py](lecture5.py) | Mã nguồn |
| [lecture5.docx](lecture5.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
| `wal_*.log` | Nhật ký WAL của Coordinator và 3 Participant |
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
cd lecture5
python lecture5.py
```

Chương trình tạo 4 file `wal_*.log` trong thư mục này. Các file kèm theo là dữ liệu mẫu của lần chạy trong báo cáo.

Cổng cần trống: 6000 đến 6003.

## Ảnh chụp màn hình

Kết quả chạy lecture5.py:

![Kết quả chạy Lecture 5](images/lecture5_1.png)
