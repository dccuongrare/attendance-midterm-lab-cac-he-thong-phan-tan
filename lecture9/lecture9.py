# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# lecture9.py = utils.py + kdc_daemon.py + server_app.py + client_app.py
# Cài thư viện: pip install pycryptodome
# Chạy cả 3 tiến trình cùng lúc:  python lecture9.py
# Hoặc chạy riêng ở 3 terminal:   python lecture9.py kdc | server | client
import socket
import json
import base64
import hmac
import os
import secrets
import sys
import multiprocessing
from Crypto.Cipher import AES
from Crypto.Hash import HMAC, SHA256
from Crypto.Util.Padding import pad, unpad

# In log ra ngay để thứ tự log của 3 tiến trình không bị đảo
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

# ==================== HÀM MẬT MÃ DÙNG CHUNG (utils.py) ====================
# Khóa bí mật cấu hình sẵn cho môi trường Lab (AES-256 yêu cầu 32 bytes)
K_A = b'12345678901234567890123456789012' # Khóa chia sẻ giữa Client (Alice) và KDC
K_B = b'abcdefghijklmnopqrstuvwxyz123456' # Khóa chia sẻ giữa Server (Bob) và KDC

def encrypt_aes_cbc(key, plaintext):
    iv = os.urandom(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    ct_bytes = cipher.encrypt(pad(plaintext.encode('utf-8'), AES.block_size))
    return base64.b64encode(iv + ct_bytes).decode('utf-8')

def decrypt_aes_cbc(key, ciphertext_b64):
    raw = base64.b64decode(ciphertext_b64)
    iv = raw[:16]
    ct_bytes = raw[16:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    pt = unpad(cipher.decrypt(ct_bytes), AES.block_size)
    return pt.decode('utf-8')

def generate_hmac(key, message):
    h = HMAC.new(key, digestmod=SHA256)
    h.update(message.encode('utf-8'))
    return h.hexdigest()

def verify_hmac(key, message, mac):
    expected_mac = generate_hmac(key, message)
    return hmac.compare_digest(expected_mac, mac)

# ==================== KDC DAEMON (kdc_daemon.py) ====================
def start_kdc(ready=None):
    host = '127.0.0.1'
    port = 5000
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen(1)
    print("[KDC] KDC Daemon is running on port 5000...")
    if ready: ready.set()

    while True:
        conn, addr = server.accept()
        data = conn.recv(4096).decode('utf-8')
        if not data: continue
        
        req = json.loads(data)
        client_id = req['client']
        server_id = req['server']
        nonce_a = req['nonce_a']

        # Bước 2 của Needham-Schroeder: KDC tạo Session Key và Ticket
        K_AB = os.urandom(32)
        K_AB_b64 = base64.b64encode(K_AB).decode('utf-8')

        print("[KDC] Ticket_Bob Generated | Session Key K_AB Created.")
        
        # Tạo Ticket cho Bob mã hóa bằng K_B
        ticket_bob_payload = json.dumps({"session_key": K_AB_b64, "client": client_id})
        ticket_bob = encrypt_aes_cbc(K_B, ticket_bob_payload)

        # Tạo thông điệp phản hồi cho Alice mã hóa bằng K_A
        response_payload = json.dumps({
            "nonce_a": nonce_a,
            "server": server_id,
            "session_key": K_AB_b64,
            "ticket_bob": ticket_bob
        })
        encrypted_response = encrypt_aes_cbc(K_A, response_payload)

        conn.sendall(encrypted_response.encode('utf-8'))
        conn.close()

# ==================== SERVER BOB (server_app.py) ====================
seen_nonces = set()
storage = {}        # Dữ liệu của server, ví dụ {"Balance": 500}
write_count = {}    # Số lần mỗi khóa được ghi, để thấy lệnh bị gửi lại có được thực thi không

def start_server(ready=None):
    host = '127.0.0.1'
    port = 5001
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen(1)
    print("[SERVER] Secure Resource Server (Bob) is running on port 5001...")
    if ready: ready.set()

    while True:
        conn, addr = server.accept()
        try:
            serve_connection(conn)
        except (OSError, ValueError, KeyError):
            print("[SERVER] Thông điệp không hợp lệ. Connection dropped.")
        finally:
            conn.close()

def serve_connection(conn):
    # Pha Xác thực Needham-Schroeder
    auth_data = conn.recv(4096).decode('utf-8')
    auth_msg = json.loads(auth_data)

    # Trích xuất K_AB từ Ticket_Bob bằng K_B
    ticket_bob_pt = json.loads(decrypt_aes_cbc(K_B, auth_msg['ticket_bob']))
    K_AB = base64.b64decode(ticket_bob_pt['session_key'])
    client_id = ticket_bob_pt['client']

    # Giải mã Nonce A từ Alice
    alice_auth_pt = json.loads(decrypt_aes_cbc(K_AB, auth_msg['auth_payload']))
    nonce_a = alice_auth_pt['nonce_a']

    # Server tạo Nonce B gửi lại Alice
    nonce_b = 10000 + secrets.randbelow(90000)
    challenge_b = encrypt_aes_cbc(K_AB, json.dumps({"nonce_b": nonce_b}))
    conn.sendall(challenge_b.encode('utf-8'))

    # Chờ Alice trả lời Nonce B - 1
    final_auth_data = conn.recv(4096).decode('utf-8')
    final_auth_pt = json.loads(decrypt_aes_cbc(K_AB, final_auth_data))

    if final_auth_pt['nonce_b_minus_1'] == nonce_b - 1:
        print(f"[SERVER] Ticket_Bob Decrypted | Nonce Challenge R_B={nonce_b} Verified.")
        conn.sendall(b"AUTH_SUCCESS")
    else:
        print(f"[SERVER] Trả lời sai Nonce Challenge R_B={nonce_b}. REPLAY ATTACK DETECTED! Connection dropped.")
        return

    # Pha giao tiếp Secure RPC: nhận nhiều lệnh cho tới khi client ngắt kết nối
    while rpc_data := conn.recv(4096).decode('utf-8'):
        if not handle_rpc(conn, K_AB, json.loads(rpc_data)):
            return

def handle_rpc(conn, K_AB, rpc_msg):
    ciphertext = rpc_msg['payload']
    hmac_val = rpc_msg['hmac']

    # Kiểm tra tính toàn vẹn HMAC
    if not verify_hmac(K_AB, ciphertext, hmac_val):
        print("[SERVER] HMAC không hợp lệ, gói tin đã bị sửa. Connection dropped.")
        return False
    rpc_pt = json.loads(decrypt_aes_cbc(K_AB, ciphertext))
    rpc_nonce = rpc_pt['nonce']

    # Chống Replay Attack bằng Nonce
    if rpc_nonce in seen_nonces:
        print(f"[SERVER] HMAC Verified OK, nhưng Nonce {rpc_nonce} đã dùng. REPLAY ATTACK DETECTED! Connection dropped.")
        return False
    seen_nonces.add(rpc_nonce)
    # Thực thi lệnh Write(key, value)
    if rpc_pt['method'] == "Write":
        key, value = rpc_pt['args']
        storage[key] = value
        write_count[key] = write_count.get(key, 0) + 1
        result = {"status": "Success", "method": "Write", key: value, "write_count": write_count[key]}
    else:
        result = {"status": "Unknown method", "method": rpc_pt['method']}
    print("[SERVER] HMAC Verified OK | Decrypted RPC Execution Successful.")
    resp_ct = encrypt_aes_cbc(K_AB, json.dumps(result))
    resp_hmac = generate_hmac(K_AB, resp_ct)
    conn.sendall(json.dumps({"payload": resp_ct, "hmac": resp_hmac}).encode('utf-8'))
    return True

# ==================== CLIENT ALICE (client_app.py) ====================
def run_client():
    # 1. Liên hệ với KDC để lấy Session Key
    nonce_a = 10000 + secrets.randbelow(90000)
    print(f"[CLIENT] Requesting Session Key for Server Bob from KDC (Nonce R_A={nonce_a})...")
    
    kdc_conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    kdc_conn.connect(('127.0.0.1', 5000))
    kdc_req = json.dumps({"client": "Alice", "server": "Bob", "nonce_a": nonce_a})
    kdc_conn.sendall(kdc_req.encode('utf-8'))
    
    kdc_resp = kdc_conn.recv(4096).decode('utf-8')
    kdc_conn.close()

    # 2. Giải mã phản hồi từ KDC bằng K_A
    kdc_resp_pt = json.loads(decrypt_aes_cbc(K_A, kdc_resp))
    # R_A phải khớp để biết đây là phản hồi mới, không phải phản hồi cũ của KDC bị gửi lại
    if kdc_resp_pt['nonce_a'] != nonce_a or kdc_resp_pt['server'] != "Bob":
        print("[CLIENT] R_A không khớp. REPLAY ATTACK DETECTED! Dừng kết nối.")
        return None
    print(f"[CLIENT] Nonce R_A={nonce_a} Verified.")
    K_AB = base64.b64decode(kdc_resp_pt['session_key'])
    ticket_bob = kdc_resp_pt['ticket_bob']
    print("[CLIENT] Decrypted Response | Ticket_Bob Forwarded to Server Bob.")

    # 3. Chuyển tiếp Ticket và xác thực với Server
    server_conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_conn.connect(('127.0.0.1', 5001))
    
    auth_payload = encrypt_aes_cbc(K_AB, json.dumps({"nonce_a": nonce_a}))
    auth_msg = json.dumps({"ticket_bob": ticket_bob, "auth_payload": auth_payload}).encode('utf-8')
    server_conn.sendall(auth_msg)

    # Nhận Nonce B từ Server
    challenge_b_ct = server_conn.recv(4096).decode('utf-8')
    nonce_b = json.loads(decrypt_aes_cbc(K_AB, challenge_b_ct))['nonce_b']

    # Trả lời Nonce B - 1 cho Server
    final_auth_ct = encrypt_aes_cbc(K_AB, json.dumps({"nonce_b_minus_1": nonce_b - 1}))
    server_conn.sendall(final_auth_ct.encode('utf-8'))

    if server_conn.recv(1024).decode('utf-8') == "AUTH_SUCCESS":
        print("[CLIENT] Secure Channel Established with Server_Bob!")

        # 4. Gửi yêu cầu RPC bảo mật
        rpc_nonce = secrets.randbits(64)
        print("[CLIENT] Executing Secure RPC: Write('Balance', 500) | Encrypted Payload + HMAC Sent.")
        rpc_body = json.dumps({"method": "Write", "args": ["Balance", 500], "nonce": rpc_nonce})
        
        rpc_ct = encrypt_aes_cbc(K_AB, rpc_body)
        rpc_hmac = generate_hmac(K_AB, rpc_ct)
        
        rpc_packet = json.dumps({"payload": rpc_ct, "hmac": rpc_hmac}).encode('utf-8')
        server_conn.sendall(rpc_packet)
        
        # Nhận kết quả RPC
        resp_data = server_conn.recv(4096).decode('utf-8')
        resp_msg = json.loads(resp_data)
        if verify_hmac(K_AB, resp_msg['payload'], resp_msg['hmac']):
            result_pt = json.loads(decrypt_aes_cbc(K_AB, resp_msg['payload']))
            print(f"[CLIENT] Received RPC Result: {result_pt}")

        # 5. Thử tấn công replay: gửi lại nguyên văn các gói tin đã đi qua mạng
        print("\n[ATTACKER] Gửi lại nguyên gói RPC Write đã bắt được trên cùng kết nối...")
        server_conn.sendall(rpc_packet)
        report_attack(server_conn)
        print("\n[ATTACKER] Mở kết nối mới, gửi lại Ticket_Bob và các gói xác thực cũ...")
        with socket.create_connection(('127.0.0.1', 5001)) as attacker:
            attacker.sendall(auth_msg)
            attacker.recv(4096)     # R_B mới, kẻ tấn công không giải mã được
            attacker.sendall(final_auth_ct.encode('utf-8'))
            report_attack(attacker)

    server_conn.close()

def report_attack(conn):
    # Server ngắt kết nối mà không trả lời nghĩa là tấn công thất bại
    try:
        reply = conn.recv(4096)
    except ConnectionError:
        reply = b""
    print("[ATTACKER] " + ("Server chấp nhận gói tin!" if reply else "Bị từ chối, không nhận được phản hồi."))

# ==================== CHƯƠNG TRÌNH CHÍNH ====================
def run_all():
    # Khởi động KDC và Server thành 2 tiến trình riêng, chờ cả hai sẵn sàng rồi chạy Client
    procs = []
    for target in (start_kdc, start_server):
        ready = multiprocessing.Event()
        p = multiprocessing.Process(target=target, args=(ready,), daemon=True)
        p.start()
        procs.append(p)
        if not ready.wait(timeout=15):
            sys.exit("Không khởi động được KDC/Server (kiểm tra cổng 5000 và 5001).")
    run_client()
    for p in procs:
        p.terminate()

if __name__ == '__main__':
    roles = {"kdc": start_kdc, "server": start_server, "client": run_client}
    if len(sys.argv) > 1:
        roles[sys.argv[1]]()
    else:
        run_all()
