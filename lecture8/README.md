# Lecture 8: Distributed Gossip & Quorum KV Store Simulator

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

Bài tập thuộc **chương 8 (Lecture 08)**. Xây dựng kho key-value gồm 5 server bản sao, kết hợp bỏ phiếu quorum, đồng bộ gossip push-pull mỗi 2 giây và tombstone cho dữ liệu đã xóa.

**Đề bài đã giao:**

- **Lab Assignment Title:** Distributed Gossip & Quorum KV Store Simulator
- **Language / Stack:** Python, Java, or Go (TCP/UDP Sockets)
- **Architecture & Core Technical Task:** 5 replica servers (S1..S5) combining Gifford Quorums (NR, NW), 2s Push-Pull Anti-Entropy gossip, and Tombstones.
- **Key Deliverables:** Replica & proxy code, anti-entropy convergence & tombstone trace logs, design report.

**Yêu cầu chi tiết trong bài giảng:**

1. Spawn 5 replica server processes (S1..S5) communicating via TCP/UDP sockets.
2. Implement Gifford's Quorum voting (configurable NR, NW).
3. Implement Push-Pull Anti-Entropy gossip synchronization between replicas (every 2 seconds, random peer).
4. Implement Death Certificates (Tombstones) for deleted key-value entries.

**Tiêu chí chấm:**

- Gifford Quorum Voting Implementation (35%): Configurable NR/NW thresholds and highest-version read resolution.
- Anti-Entropy Sync Logic (30%): Periodic 2-second Push-Pull gossip synchronization between random peers.
- Tombstone Handling (25%): Death Certificates (is_tombstone) for reliable distributed key deletions.
- Documentation (10%): Clear code comments and architectural summary of convergence behavior.

## Các file

| File | Nội dung |
|---|---|
| [lecture8.py](lecture8.py) | Mã nguồn |
| [lecture8.docx](lecture8.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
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
cd lecture8
python lecture8.py
```

Có thể tự chọn N_r và N_w, ví dụ `python lecture8.py 2 4`. Cấu hình vi phạm luật quorum sẽ bị từ chối.

Cổng cần trống: 7001 đến 7005.

## Ảnh chụp màn hình

Kết quả chạy lecture8.py:

![Kết quả chạy Lecture 8](images/lecture8_1.png)
