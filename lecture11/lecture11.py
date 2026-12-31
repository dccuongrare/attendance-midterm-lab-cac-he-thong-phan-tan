# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lab 2 (Lecture 11): RESTful Order Management Service
# Cài thư viện: pip install fastapi uvicorn pyyaml
# Chạy: python lecture11.py, tài liệu API tại http://127.0.0.1:8000/docs
import base64
import hashlib
import hmac
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from typing import Dict, List, Literal

import uvicorn
import yaml
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

BASE_URL = "http://127.0.0.1:8000"
YAML_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "openapi.yaml")

app = FastAPI(title="RESTful Order Management Service", version="1.0.0")


# ==================== MÔ HÌNH DỮ LIỆU ====================
class OrderInput(BaseModel):
    # Client chỉ được gửi các trường này. Trạng thái đơn do server quản lý
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    item: str = Field(min_length=1, max_length=100)
    quantity: int = Field(default=1, ge=1, le=1000)


class Order(BaseModel):
    id: int
    item: str
    quantity: int
    status: Literal["UNPAID", "PAID", "SHIPPED"]


class Link(BaseModel):
    href: str
    method: str


class OrderResponse(BaseModel):
    data: Order
    links: Dict[str, Link] = Field(alias="_links")


class OrderList(BaseModel):
    data: List[OrderResponse]
    links: Dict[str, Link] = Field(alias="_links")


class LoginInput(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class Message(BaseModel):
    message: str


class Error(BaseModel):
    detail: str


# Database Mock
db_users = {"cuong": "123456"}      # Tài khoản mẫu cho bài lab
db_orders = {102: {"id": 102, "item": "Sony BRAVIA", "quantity": 1, "status": "UNPAID"}}
next_id = 103
db_lock = threading.Lock()          # FastAPI xử lý nhiều request song song


# ==================== 3. XÁC THỰC JWT (HS256) ====================
JWT_SECRET = os.urandom(32)         # Khóa ký mới mỗi lần chạy, token cũ sẽ hết hiệu lực
TOKEN_TTL = 3600
bearer = HTTPBearer(auto_error=False, bearerFormat="JWT")


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign(signing_input: str, secret: bytes) -> bytes:
    return hmac.new(secret, signing_input.encode(), hashlib.sha256).digest()


def create_jwt(username: str, ttl: int = TOKEN_TTL, secret: bytes = JWT_SECRET) -> str:
    # JWT = base64(header).base64(payload).base64(chữ ký)
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64url(json.dumps({"sub": username, "exp": int(time.time()) + ttl}).encode())
    return f"{header}.{payload}.{b64url(sign(f'{header}.{payload}', secret))}"


def verify_jwt(token: str) -> str:
    # Kiểm tra chữ ký trước, sau đó mới đọc nội dung. Trả về username
    try:
        header, payload, signature = token.split(".")
        if json.loads(b64url_decode(header))["alg"] != "HS256":
            raise ValueError
        if not hmac.compare_digest(b64url_decode(signature), sign(f"{header}.{payload}", JWT_SECRET)):
            raise ValueError
        claims = json.loads(b64url_decode(payload))
    except (ValueError, KeyError, TypeError):
        raise unauthorized("Invalid JWT") from None
    if claims["exp"] <= time.time():
        raise unauthorized("JWT expired")
    return claims["sub"]


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def jwt_auth_filter(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    # Đọc token từ header Authorization: Bearer <JWT>
    if credentials is None:
        raise unauthorized("Missing Bearer token")
    return verify_jwt(credentials.credentials)


# ==================== 4. HATEOAS ====================
def append_hateoas(order: dict) -> dict:
    # Chỉ đưa ra những hành động hợp lệ với trạng thái hiện tại
    uri = f"/api/v1/orders/{order['id']}"
    links = {"self": {"href": uri, "method": "GET"}}
    if order["status"] == "UNPAID":
        links["update"] = {"href": uri, "method": "PUT"}
        links["pay"] = {"href": f"{uri}/pay", "method": "POST"}
        links["cancel"] = {"href": uri, "method": "DELETE"}
    elif order["status"] == "PAID":
        links["ship"] = {"href": f"{uri}/ship", "method": "POST"}
    return {"data": dict(order), "_links": links}


# ==================== 1. & 2. TÀI NGUYÊN VÀ MÃ TRẠNG THÁI ====================
def log(request: Request, code: int, note: str):
    print(f"[HTTP {request.method} {request.url.path}] -> {code} {HTTPStatus(code).phrase} | {note}")


@app.exception_handler(StarletteHTTPException)
def http_error(request: Request, err: StarletteHTTPException):
    log(request, err.status_code, err.detail)
    return JSONResponse({"detail": err.detail}, err.status_code, headers=err.headers)


@app.exception_handler(RequestValidationError)
def bad_request(request: Request, err: RequestValidationError):
    # FastAPI mặc định trả 422, đề yêu cầu 400 Bad Request
    detail = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in err.errors())
    log(request, 400, detail)
    return JSONResponse({"detail": detail}, 400)


def find_order(order_id: int) -> dict:
    if order_id not in db_orders:
        raise HTTPException(404, f"Order {order_id} not found.")
    return db_orders[order_id]


def require_status(order: dict, expected: str, action: str):
    if order["status"] != expected:
        raise HTTPException(409, f"Cannot {action} {order['status'].lower()} order.")


def errors(*codes: int) -> dict:
    # Khai báo các mã lỗi có thể xảy ra để đưa vào tài liệu OpenAPI
    return {code: {"model": Error, "description": HTTPStatus(code).phrase} for code in codes}


@app.post("/api/v1/auth/token", response_model=TokenResponse, responses=errors(400, 401), tags=["auth"])
def login(body: LoginInput, request: Request):
    expected = db_users.get(body.username)
    if expected is None or not hmac.compare_digest(body.password.encode(), expected.encode()):
        raise unauthorized("Wrong username or password")
    log(request, 200, "JWT issued.")
    return {"access_token": create_jwt(body.username), "token_type": "Bearer", "expires_in": TOKEN_TTL}


@app.get("/api/v1/orders", response_model=OrderList, responses=errors(401), tags=["orders"])
def list_orders(request: Request, user: str = Depends(jwt_auth_filter)):
    with db_lock:
        orders = [append_hateoas(o) for o in db_orders.values()]
    log(request, 200, f"{len(orders)} order(s) returned.")
    return {"data": orders, "_links": {"self": {"href": "/api/v1/orders", "method": "GET"},
                                       "create": {"href": "/api/v1/orders", "method": "POST"}}}


@app.post("/api/v1/orders", status_code=201, response_model=OrderResponse, responses=errors(400, 401),
          tags=["orders"])
def create_order(body: OrderInput, request: Request, response: Response, user: str = Depends(jwt_auth_filter)):
    global next_id
    with db_lock:
        order = {"id": next_id, **body.model_dump(), "status": "UNPAID"}
        db_orders[next_id] = order
        next_id += 1
        result = append_hateoas(order)
    response.headers["Location"] = f"/api/v1/orders/{order['id']}"
    log(request, 201, f"Order {order['id']} created.")
    return result


@app.get("/api/v1/orders/{order_id}", response_model=OrderResponse, responses=errors(400, 401, 404),
         tags=["orders"])
def get_order(order_id: int, request: Request, user: str = Depends(jwt_auth_filter)):
    with db_lock:
        result = append_hateoas(find_order(order_id))
    log(request, 200, "Payload + HATEOAS _links returned.")
    return result


@app.put("/api/v1/orders/{order_id}", response_model=OrderResponse, responses=errors(400, 401, 404, 409),
         tags=["orders"])
def replace_order(order_id: int, body: OrderInput, request: Request, user: str = Depends(jwt_auth_filter)):
    # PUT thay toàn bộ nội dung đơn, gửi lại nhiều lần vẫn cho cùng kết quả
    with db_lock:
        order = find_order(order_id)
        require_status(order, "UNPAID", "update")
        order.update(body.model_dump())
        result = append_hateoas(order)
    log(request, 200, "Order replaced.")
    return result


@app.delete("/api/v1/orders/{order_id}", response_model=Message, responses=errors(400, 401, 404, 409),
            tags=["orders"])
def delete_order(order_id: int, request: Request, user: str = Depends(jwt_auth_filter)):
    with db_lock:
        require_status(find_order(order_id), "UNPAID", "delete")
        del db_orders[order_id]
    log(request, 200, "Order cancelled.")
    return {"message": "Order cancelled"}


@app.post("/api/v1/orders/{order_id}/pay", response_model=OrderResponse, responses=errors(400, 401, 404, 409),
          tags=["orders"])
def pay_order(order_id: int, request: Request, user: str = Depends(jwt_auth_filter)):
    with db_lock:
        order = find_order(order_id)
        require_status(order, "UNPAID", "pay")
        order["status"] = "PAID"
        result = append_hateoas(order)
    log(request, 200, "JWT Validated | State Updated to PAID.")
    return result


@app.post("/api/v1/orders/{order_id}/ship", response_model=OrderResponse, responses=errors(400, 401, 404, 409),
          tags=["orders"])
def ship_order(order_id: int, request: Request, user: str = Depends(jwt_auth_filter)):
    with db_lock:
        order = find_order(order_id)
        require_status(order, "PAID", "ship")
        order["status"] = "SHIPPED"
        result = append_hateoas(order)
    log(request, 200, "JWT Validated | State Updated to SHIPPED.")
    return result


# ==================== 5. ĐẶC TẢ OPENAPI 3.0 ====================
def openapi_30() -> dict:
    if app.openapi_schema is None:
        spec = get_openapi(title=app.title, version=app.version, openapi_version="3.0.3", routes=app.routes,
                           servers=[{"url": BASE_URL}])
        # Lỗi dữ liệu đầu vào trả về 400 nên bỏ mã 422 mà FastAPI tự thêm
        for path in spec["paths"].values():
            for operation in path.values():
                operation["responses"].pop("422", None)
        for name in ("HTTPValidationError", "ValidationError"):
            spec["components"]["schemas"].pop(name, None)
        app.openapi_schema = spec
    return app.openapi_schema


app.openapi = openapi_30


def export_openapi_yaml():
    with open(YAML_FILE, "w", encoding="utf-8") as f:
        yaml.safe_dump(app.openapi(), f, sort_keys=False, allow_unicode=True)
    print(f"[OPENAPI] Đã xuất đặc tả OpenAPI {app.openapi()['openapi']}: {os.path.basename(YAML_FILE)}")


# ==================== CLIENT GỌI THỬ API ====================
def call_api(method: str, path: str, token: str | None = None, body: dict | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            code, result = resp.status, json.load(resp)
    except urllib.error.HTTPError as err:
        code, result = err.code, json.load(err)
    order = result.get("data")
    if isinstance(order, dict):
        note = f"{order['item']} x{order['quantity']}, {order['status']}, _links: {', '.join(result['_links'])}"
    else:
        note = result.get("detail") or result.get("message") or ""
    print(f"[CLIENT] {method} {path} -> {code} {note}")
    return result


def follow(result: dict, rel: str, token: str, body: dict | None = None) -> dict:
    # Client đi theo liên kết server trả về, không tự ghép URL
    link = result["_links"][rel]
    return call_api(link["method"], link["href"], token, body)


def run_demo():
    print("\n--- 1. Bộ lọc JWT ---")
    call_api("GET", "/api/v1/orders/102")
    call_api("GET", "/api/v1/orders/102", create_jwt("cuong", secret=b"khoa gia mao"))
    call_api("GET", "/api/v1/orders/102", create_jwt("cuong", ttl=-1))
    token = call_api("POST", "/api/v1/auth/token", body={"username": "cuong", "password": "123456"})["access_token"]

    print("\n--- 2. Đơn 102: Pay -> Ship theo liên kết HATEOAS ---")
    order = call_api("GET", "/api/v1/orders/102", token)
    print(json.dumps(order["_links"], indent=2))
    order = follow(order, "pay", token)
    call_api("DELETE", "/api/v1/orders/102", token)
    follow(order, "ship", token)

    print("\n--- 3. Đơn mới: tạo, sửa, hủy ---")
    order = call_api("POST", "/api/v1/orders", token, {"item": "Laptop", "quantity": 1})
    order = follow(order, "update", token, {"item": "Laptop", "quantity": 2})
    follow(order, "cancel", token)
    follow(order, "self", token)
    call_api("POST", "/api/v1/orders", token, {"item": "Laptop", "quantity": 0})


if __name__ == "__main__":
    export_openapi_yaml()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise SystemExit("Không khởi động được server (kiểm tra cổng 8000).")
        time.sleep(0.1)

    run_demo()

    print("\nServer vẫn đang chạy: http://127.0.0.1:8000/docs (Ctrl+C để dừng)")
    try:
        while thread.is_alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        server.should_exit = True
        thread.join()
