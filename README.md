# Attendance, Mid-term Lab môn Các hệ thống phân tán

- **Sinh viên:** Đỗ Cao Cường
- **MSSV:** N23DCCN007
- **Môn học:** Hệ thống phân tán (INT1405)

Mỗi thư mục là một bài lab, gồm file `.py` chạy được và báo cáo `.docx`. Cuối mỗi báo cáo có bảng đối chiếu với tiêu chí chấm.

## Nhóm 1: Attendance Labs

| Bài | Nội dung |
|---|---|
| [Lecture 1](lecture1) | Client-Server Form-Validation Split Layout |
| [Lecture 2](lecture2) | Communication & Naming Lab (RPC stub, mini-DHT) |
| [Lecture 3](lecture3) | Logical Clock Simulator (Lamport, Vector Clock) |
| [Lecture 6](lecture6) | Quorum-Based Key-Value Store |
| [Lecture 7](lecture7) | Client-Centric Session Proxy Simulator |
| [Lecture 12](lecture12) | Distributed File System (NFS/HDFS) Simulator |

## Nhóm 2: Mid-term Exam Labs

| Bài | Nội dung |
|---|---|
| [Lecture 4](lecture4) | Distributed Leader Election Simulator (Bully) |
| [Lecture 5](lecture5) | Two-Phase Commit Simulator (kèm file WAL `wal_*.log`) |
| [Lecture 8](lecture8) | Distributed Gossip & Quorum KV Store Simulator |
| [Lecture 9](lecture9) | Secure RPC & KDC Authentication Proxy Simulator |
| [Lecture 10](lecture10) | Secure Group Multicast & ABAC Policy Simulator |
| [Lecture 11](lecture11) | RESTful Order Management & OpenAPI Simulator (kèm `openapi.yaml`) |

## Cách chạy

Cần Python 3.10 trở lên.

```
pip install -r requirements.txt
cd lecture1
python lecture1.py
```

Các bài khác chạy tương tự. Nên chạy từng bài một vì một số bài dùng chung cổng. Lecture 1 và Lecture 11 là máy chủ web ở cổng 8000, nhấn Ctrl+C để dừng.
