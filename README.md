# Attendance, Mid-term Lab môn Các hệ thống phân tán

## Thông tin

| Mục | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Môn học phần | INT1405 - Hệ thống Phân tán |
| Họ tên sinh viên | Đỗ Cao Cường |
| Mã sinh viên | N23DCCN007 |
| Email trường | n23dccn007@student.ptithcm.edu.vn |

Mỗi thư mục là một bài lab, gồm mã nguồn, báo cáo Word, ảnh chụp màn hình và README ghi đề bài, cách cài đặt, cách chạy.

## Bài chuyên cần (Group 1 - Attendance Labs)

| Bài | Nội dung |
|---|---|
| [Lecture 1](lecture1) | Client-Server Form-Validation Split Layout |
| [Lecture 2](lecture2) | Communication & Naming Lab (RPC / DNS) |
| [Lecture 3](lecture3) | Logical Clock Simulator |
| [Lecture 6](lecture6) | Quorum-Based Key-Value Store (Voting Rules) |
| [Lecture 7](lecture7) | Client-Centric Session Proxy Simulator |
| [Lecture 12](lecture12) | Distributed File System (NFS/HDFS) Simulator |

## Bài giữa kỳ (Group 2 - Midterm Exam Labs)

| Bài | Nội dung |
|---|---|
| [Lecture 4](lecture4) | Distributed Leader Election Simulator |
| [Lecture 5](lecture5) | Two-Phase Commit (2PC) Simulator |
| [Lecture 8](lecture8) | Distributed Gossip & Quorum KV Store Simulator |
| [Lecture 9](lecture9) | Secure RPC & KDC Authentication Proxy Simulator |
| [Lecture 10](lecture10) | Secure Group Multicast & ABAC Policy Simulator |
| [Lecture 11](lecture11) | RESTful Order Management & OpenAPI Simulator |

Lecture 11 có tên trong cả biểu mẫu chuyên cần và biểu mẫu giữa kỳ.

## Cài đặt và chạy

Cần Python 3.10 trở lên.

**Bước 1. Cài đặt (làm một lần cho tất cả các bài):**

```
git clone https://github.com/dccuongrare/attendance-midterm-lab-cac-he-thong-phan-tan.git
cd attendance-midterm-lab-cac-he-thong-phan-tan
pip install -r requirements.txt
```

**Bước 2. Chạy bài lab:**

Tất cả các bài chạy tương tự nhau: từ thư mục gốc của repo, vào thư mục của bài rồi chạy file Python cùng tên. Ví dụ với Lecture 1:

```
cd lecture1
python lecture1.py
```

Với bài khác, thay số 1 bằng số của bài đó (từ 1 đến 12). Chạy từng bài một vì một số bài dùng chung cổng.

**Các bài có thêm thao tác riêng:**

| Bài | Thao tác thêm |
|---|---|
| Lecture 1 | Sau khi chạy, mở http://127.0.0.1:8000 trên trình duyệt để nhập form. Nhấn Ctrl+C để dừng. |
| Lecture 5 | Chương trình ghi lại 4 file `wal_*.log` trong thư mục `lecture5`. Mở các file này để xem nhật ký WAL. |
| Lecture 8 | Có thể tự chọn N_r và N_w, ví dụ `python lecture8.py 2 4`. Cấu hình vi phạm luật quorum sẽ bị từ chối, ví dụ `python lecture8.py 2 2`. |
| Lecture 9 | Lệnh chung chạy cả 3 tiến trình. Để xem riêng từng tiến trình, mở 3 terminal và lần lượt chạy `python lecture9.py kdc`, `python lecture9.py server`, `python lecture9.py client`. |
| Lecture 11 | Sau khi chạy, mở http://127.0.0.1:8000/docs để xem tài liệu API. Tài khoản mẫu: `cuong` / `123456`. Nhấn Ctrl+C để dừng. |
| Lecture 12 | Chương trình tạo thư mục `hdfs_data` trong `lecture12` để chứa các chunk. |

Các bài còn lại (Lecture 2, 3, 4, 6, 7, 10) chạy đúng theo lệnh chung, không cần thao tác thêm.
