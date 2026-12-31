# Lecture 12: Distributed File System (NFS/HDFS) Simulator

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

Bài tập thuộc **chương 12 (Lecture 12)**. Mô phỏng hệ thống tập tin phân tán với 1 Server và 3 Client qua socket: file handle, bộ nhớ đệm close-to-open có TTL của NFS và nhân bản chunk 2 bản của HDFS.

**Đề bài đã giao:**

- **Lab Assignment Title:** Distributed File System (NFS/HDFS) Simulator
- **Language / Stack:** Python, Java, or Go (Sockets)
- **Architecture & Core Technical Task:** Socket-based VFS/Metadata Server and 3 Clients implementing NFS file handles, Close-to-Open TTL, and HDFS 2x chunks.
- **Key Deliverables:** Server & client source code, RPC interaction console trace, design report.

**Yêu cầu chi tiết trong bài giảng:**

1. Implement File Handle generation and VFS lookup table.
2. Implement Close-to-Open consistency caching with `mtime` TTL validation.
3. Implement HDFS 2x Chunk Replication across simulated DataNode storage directories.
4. Log client/server RPC interaction traces to terminal console.

**Tiêu chí chấm:**

- NFS File Handle & RPC VFS Lookup Implementation (30%): Opaque file handle generation and VFS path lookup table.
- Close-to-Open Caching & TTL Attribute Validation (30%): Client caching with mtime TTL expiration and cache invalidation.
- HDFS Chunk Slicing & Replication Recovery (25%): 2x chunk replication across simulated DataNodes and failure recovery.
- Code Quality, Documentation & Design Report (15%): Clean socket architecture, trace logs, and concise report.

## Các file

| File | Nội dung |
|---|---|
| [lecture12.py](lecture12.py) | Mã nguồn |
| [lecture12.docx](lecture12.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture12
python lecture12.py
```

Chương trình tạo thư mục `hdfs_data` để chứa chunk, và tạo lại thư mục này ở mỗi lần chạy.

Cổng cần trống: 7200.

## Ảnh chụp màn hình

Kết quả chạy lecture12.py (phần 1):

![Kết quả chạy Lecture 12](images/lecture12_1.png)

Kết quả chạy lecture12.py (phần 2):

![Kết quả chạy Lecture 12](images/lecture12_2.png)
