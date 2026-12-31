# Lecture 3: Logical Clock Simulator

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

Bài tập thuộc **chương 3 (Lecture 03)**. Mô phỏng 3 tiến trình P0, P1, P2 chạy đồng thời, giao tiếp qua hàng đợi an toàn luồng. Mỗi tiến trình duy trì đồng hồ Lamport và đồng hồ vector, tự phát hiện sự kiện xung đột.

**Đề bài đã giao:**

- **Lab Assignment Title:** Logical Clock Simulator
- **Language / Stack:** Python 3, Java, or Go (Threads + Queues)
- **Architecture & Core Technical Task:** 3 concurrent thread processes (P0, P1, P2) communicating via thread-safe queues with Lamport & Vector clocks.
- **Key Deliverables:** Executable source code, event execution log showing Lamport/Vector updates & conflicts.

**Yêu cầu chi tiết trong bài giảng:**

1. Architecture: Implement 3 concurrent thread processes (P0, P1, P2) communicating via thread-safe queues.
2. Clock Data Structures: scalar integer counter for Lamport clocks; integer array of size 3 for Vector clocks.
3. Random Event Generator: internal local compute event, message send event, message receive event (component-wise max merge).
4. Concurrency Detection: automated log when received vector clock is concurrently conflict with local vector clock.
5. Thread architecture diagram; synchronization MUST use message-passing queues rather than shared global memory variables.

**Tiêu chí chấm:**

- Lamport Clock Update Mechanics (25%): Correct max() and increment handling on local, send, and receive events.
- Vector Clock Merge Logic (35%): Correct component-wise max merge across size-3 integer arrays.
- Concurrency Conflict Detection (20%): Accurate evaluation of vector concurrency operator (||) and conflict logging.
- Code Quality & Logging Transparency (20%): Clean multi-threaded synchronization and detailed output traces.

## Các file

| File | Nội dung |
|---|---|
| [lecture3.py](lecture3.py) | Mã nguồn |
| [lecture3.docx](lecture3.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture3
python lecture3.py
```

Kết quả khác nhau sau mỗi lần chạy vì sự kiện được chọn ngẫu nhiên.

## Ảnh chụp màn hình

Kết quả chạy lecture3.py:

![Kết quả chạy Lecture 3](images/lecture3_1.png)
