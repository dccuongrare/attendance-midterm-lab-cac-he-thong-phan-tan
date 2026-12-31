# Lecture 9: Secure RPC & KDC Authentication Proxy Simulator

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

Bài tập thuộc **chương 9 (Lecture 09)**. Xây dựng 3 tiến trình KDC, Client và Server. Hai bên xác thực theo Needham-Schroeder, mã hóa RPC bằng AES-CBC, kiểm tra toàn vẹn bằng HMAC-SHA256 và chống gửi lại bằng nonce.

**Đề bài đã giao:**

- **Lab Assignment Title:** Secure RPC & KDC Authentication Proxy Simulator
- **Language / Stack:** Python, Java, or Go (Sockets + Crypto)
- **Architecture & Core Technical Task:** 3 socket processes (KDC Daemon, Client, Secure Server) using Needham-Schroeder tickets, AES-CBC, HMAC-SHA256, and Nonces.
- **Key Deliverables:** 3-process simulator code, encrypted/authenticated RPC trace log, security report.

**Yêu cầu chi tiết trong bài giảng:**

1. KDC Authentication: Implement Needham-Schroeder ticket granting sequence.
2. Secure RPC Channel: Encrypt RPC payloads using AES-CBC with session key K_AB.
3. Integrity Verification: Attach HMAC-SHA256 checksums to all RPC messages.
4. Anti-Replay Protection: Enforce nonce verification to detect and reject replayed RPC packets.

**Tiêu chí chấm:**

- KDC Handshake & Ticket Generation (35%): Implements Needham-Schroeder ticket granting sequence and session key K_AB.
- AES Encryption & HMAC Channel Security (30%): Encrypts RPC payloads with AES-CBC and attaches HMAC-SHA256 integrity tags.
- Nonce Replay Mitigation (25%): Enforces nonce verification to detect and reject replayed RPC packets.
- Documentation & Code Structure (10%): Clean modular cryptographic code and security design report.

## Các file

| File | Nội dung |
|---|---|
| [lecture9.py](lecture9.py) | Mã nguồn |
| [lecture9.docx](lecture9.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture9
python lecture9.py
```

Lệnh trên chạy cả 3 tiến trình. Cũng có thể mở 3 terminal và lần lượt chạy `python lecture9.py kdc`, `python lecture9.py server`, `python lecture9.py client`.

Cổng cần trống: 5000, 5001.

## Ảnh chụp màn hình

Kết quả chạy lecture9.py:

![Kết quả chạy Lecture 9](images/lecture9_1.png)
