# Lecture 11: RESTful Order Management & OpenAPI Simulator

## Thông tin

| Mục | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Môn học phần | INT1405 - Hệ thống Phân tán |
| Họ tên sinh viên | Đỗ Cao Cường |
| Mã sinh viên | N23DCCN007 |
| Email trường | n23dccn007@student.ptithcm.edu.vn |
| Nhóm bài tập | Giữa kỳ (Group 2 - Midterm Exam Labs); biểu mẫu chuyên cần cũng ghi Lecture 11 |

## Mô tả bài tập

Bài tập thuộc **chương 11 (Lecture 11)**. Xây dựng dịch vụ REST quản lý đơn hàng tại /api/v1/orders, dùng đúng mã trạng thái HTTP, có liên kết HATEOAS, xác thực JWT và đặc tả OpenAPI 3.0.

**Đề bài đã giao:**

- **Lab Assignment Title:** RESTful Order Management & OpenAPI Simulator
- **Language / Stack:** Python (Flask/FastAPI), Java (Spring Boot), or Go (Gin)
- **Architecture & Core Technical Task:** Richardson Level 2+ REST service (/api/v1/orders) with HTTP status codes, HATEOAS _links, JWT auth, and OpenAPI 3.0 YAML.
- **Key Deliverables:** REST service code, OpenAPI 3.0 YAML spec, HTTP execution trace log.

**Yêu cầu chi tiết trong bài giảng:**

1. Implement resource URIs (`/api/v1/orders`) mapping standard HTTP verbs (GET, POST, PUT, DELETE).
2. Enforce HTTP status codes (200 OK, 201 Created, 400 Bad Request, 404 Not Found, 409 Conflict).
3. Implement JWT-based Bearer Token authentication filter.
4. Include HATEOAS `_links` in response payloads for order state transitions (Pay, Cancel, Ship).
5. Export valid OpenAPI 3.0 YAML specification file.

**Tiêu chí chấm:**

- RESTful Resource Design & HTTP Verb Semantics (35%): Maps GET, POST, PUT, DELETE on /api/v1/orders with proper 2xx/4xx status codes.
- HATEOAS Hypermedia Links & State Transitions (25%): Embeds _links in responses for valid order transitions (Pay, Cancel, Ship).
- JWT Authentication Filter & Error Handling (25%): Validates Bearer JWT tokens and enforces 401/409 conflict handling.
- OpenAPI 3.0 Contract Specification & Documentation (15%): Exports valid OpenAPI 3.0 YAML contract and clear API documentation.

## Các file

| File | Nội dung |
|---|---|
| [lecture11.py](lecture11.py) | Mã nguồn |
| [lecture11.docx](lecture11.docx) | Báo cáo: thiết kế, kết quả, đối chiếu tiêu chí chấm |
| [openapi.yaml](openapi.yaml) | Đặc tả OpenAPI 3.0 |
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
cd lecture11
python lecture11.py
```

Chương trình tự gọi thử API rồi giữ máy chủ hoạt động. Mở http://127.0.0.1:8000/docs để xem tài liệu. Tài khoản mẫu: `cuong` / `123456`. Nhấn Ctrl+C để dừng.

Cổng cần trống: 8000.

## Ảnh chụp màn hình

Kết quả chạy lecture11.py (phần 1):

![Kết quả chạy Lecture 11](images/lecture11_1.png)

Kết quả chạy lecture11.py (phần 2):

![Kết quả chạy Lecture 11](images/lecture11_2.png)

Tài liệu API tại /docs:

![Tài liệu API tại /docs](images/lecture11_web_docs.png)
