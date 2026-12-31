# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# lecture1.py = server_app.py (Task 1) + client_app.html (Task 2)
# Cài thư viện: pip install fastapi uvicorn python-multipart
# Chạy: python lecture1.py, rồi mở http://127.0.0.1:8000
from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import time
import uvicorn

app = FastAPI()

# Bổ sung cấu hình CORS để cho phép trình duyệt gửi request từ file HTML local
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cho phép mọi nguồn (bao gồm cả file://)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Task 2: trang client, kiểm tra dữ liệu ngay trên trình duyệt bằng JavaScript ---
CLIENT_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Latency Hiding Demo</title>
</head>
<body>
    <h2>User Registration</h2>
    <form id="regForm">
        Username: <input type="text" id="username" required><br><br>
        Email: <input type="text" id="email" required><br><br>
        <button type="button" onclick="submitForm()">Register</button>
    </form>
    <p id="feedback" style="color: red;"></p>

    <script>
        function submitForm() {
            const user = document.getElementById("username").value.trim();
            const email = document.getElementById("email").value.trim();
            const feedback = document.getElementById("feedback");
            feedback.style.color = "red";

            // Instant Local Feedback: Kiểm duyệt định dạng dữ liệu cục bộ
            if (user.length < 5 || !email.includes("@")) {
                feedback.innerText = "Lỗi: Username phải >= 5 ký tự và Email phải chứa '@'!";
                return; // Ngăn không cho gửi request, tiết kiệm thời gian chờ mạng
            }

            feedback.style.color = "blue";
            feedback.innerText = "Dữ liệu hợp lệ. Đang gửi đến máy chủ...";
            
            // Nếu dữ liệu chuẩn, mới thực hiện truyền tải qua mạng
            fetch("http://127.0.0.1:8000/register", {
                method: "POST",
                headers: {"Content-Type": "application/x-www-form-urlencoded"},
                // URLSearchParams mã hóa các ký tự đặc biệt (&, +, =) để người dùng không chèn thêm được trường
                body: new URLSearchParams({username: user, email: email})
            }).then(async res => {
                const data = await res.json();
                // Server là nơi quyết định cuối cùng, vẫn có thể từ chối dữ liệu mà client cho là hợp lệ
                if (!res.ok) throw new Error("Máy chủ từ chối: " + data.detail);
                feedback.innerText = data.message;
            }).catch(err => {
                feedback.style.color = "red";
                feedback.innerText = err instanceof TypeError ? "Lỗi kết nối" : err.message;
            });
        }
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def client_page():
    return CLIENT_HTML

# --- Task 1: kiểm tra dữ liệu phía server, có độ trễ mô phỏng ---
@app.post("/register")
def register_user(username: str = Form(...), email: str = Form(...)):
    # Mô phỏng Slow Round-Trip Penalty trên mạng WAN
    time.sleep(2.0) 
    
    # Kiểm tra lại toàn bộ: client có thể bị sửa hoặc bị bỏ qua (ví dụ gửi thẳng bằng curl)
    username, email = username.strip(), email.strip()
    if len(username) < 5 or "@" not in email:
        raise HTTPException(status_code=400, detail="Invalid data format")
    return {"status": "Success", "message": "User registered successfully"}

if __name__ == "__main__":
    print("Mở trình duyệt tại: http://127.0.0.1:8000 (Ctrl+C để dừng)")
    uvicorn.run(app, host="127.0.0.1", port=8000)
