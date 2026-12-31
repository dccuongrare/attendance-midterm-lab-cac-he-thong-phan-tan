# Lecture 10: Secure Group Multicast & ABAC Policy Simulator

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

Bài tập thuộc **chương 10 (Lecture 10)**. Key Server quản lý cây khóa LKH cho 8 client, đổi khóa khi có người vào hoặc rời nhóm, mã hóa multicast bằng AES-256-GCM và kiểm tra quyền gửi bằng chính sách ABAC.

**Đề bài đã giao:**

- **Lab Assignment Title:** Secure Group Multicast & ABAC Policy Simulator
- **Language / Stack:** Python, Java, or Go (Sockets + AES-GCM)
- **Architecture & Core Technical Task:** Key Controller managing LKH binary tree across 8 multicast clients (O(log N) Join/Leave), AES-256-GCM, and ABAC engine.
- **Key Deliverables:** Key Server & client code, forward/backward secrecy verification trace, design report.

**Yêu cầu chi tiết trong bài giảng:**

1. Implement LKH Binary Key Tree for dynamic group rekeying (Join/Leave).
2. Encrypt multicast payloads using AES-256-GCM with root group key.
3. Implement ABAC Policy Engine verifying Subject, Action, and Time attributes.
4. Log console traces showing O(log N) rekey message exchanges.

**Tiêu chí chấm:**

- LKH Binary Tree & Rekeying Logic (35%): Implements O(log N) Join (Forward Secrecy) and Leave (Backward Secrecy) rekeying.
- AES Multicast Encryption & Decryption (30%): Encrypts multicast payloads using AES-256-GCM with active root group key.
- ABAC Policy Engine Evaluation (25%): Enforces Subject, Action, and Time attributes before dispatching messages.
- Code Structure & Design Report (10%): Clean socket/tree implementation and verification checklist report.

## Các file

| File | Nội dung |
|---|---|
| [lecture10.py](lecture10.py) | Mã nguồn |
| [lecture10.docx](lecture10.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture10
python lecture10.py
```

Cổng cần trống: 7100.

## Ảnh chụp màn hình

Kết quả chạy lecture10.py:

![Kết quả chạy Lecture 10](images/lecture10_1.png)
