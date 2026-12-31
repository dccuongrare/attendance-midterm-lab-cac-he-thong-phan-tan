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

```
git clone https://github.com/dccuongrare/attendance-midterm-lab-cac-he-thong-phan-tan.git
cd attendance-midterm-lab-cac-he-thong-phan-tan
pip install -r requirements.txt
cd lecture1
python lecture1.py
```

Các bài khác chạy tương tự. Nên chạy từng bài một vì một số bài dùng chung cổng.
