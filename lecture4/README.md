# Lecture 4: Distributed Leader Election Simulator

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

Bài tập thuộc **chương 4 (Lecture 04)**. Mô phỏng 5 tiến trình P1 đến P5 giao tiếp qua socket. Khi leader P5 bị tắt, các tiến trình còn lại tự phát hiện và bầu leader mới bằng thuật toán Bully.

**Đề bài đã giao:**

- **Lab Assignment Title:** Distributed Leader Election Simulator
- **Language / Stack:** Python, Java, or Go (Multi-threaded Sockets)
- **Architecture & Core Technical Task:** 5 socket processes (P1..P5) implementing Bully or Ring election with coordinator crash injection (P5 terminated).
- **Key Deliverables:** Executable simulator code, console election trace log, 2-page architectural design report.

**Yêu cầu chi tiết trong bài giảng:**

1. Multi-Threaded Architecture: Spawn 5 process instances P1 … P5 communicating over sockets.
2. Protocol Implementation: Implement Bully Algorithm OR Ring Election Protocol.
3. Fault Injection: Simulate coordinator crash by terminating active leader thread P5.
4. Verification: Confirm remaining nodes detect timeout and elect new leader P4.

**Tiêu chí chấm:**

- Election Protocol Logic (40%): Correct Bully Algorithm or Ring Election message state machine.
- Automated Failure Detection (30%): Timeout detection upon coordinator P5 crash and automatic re-election of P4.
- Execution Trace Output (20%): Clear console trace showing ELECTION, OK, and COORDINATOR messages.
- Design Report (10%): 2-page architectural design report covering message complexity and edge cases.

## Các file

| File | Nội dung |
|---|---|
| [lecture4.py](lecture4.py) | Mã nguồn |
| [lecture4.docx](lecture4.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture4
python lecture4.py
```

Cổng cần trống: 5001 đến 5005.

## Ảnh chụp màn hình

Kết quả chạy lecture4.py:

![Kết quả chạy Lecture 4](images/lecture4_1.png)
