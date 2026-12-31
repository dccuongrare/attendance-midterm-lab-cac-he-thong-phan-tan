# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lecture 8 (Quorum & Gossip Anti-Entropy)
# 5 server bản sao S1..S5 là 5 tiến trình riêng, giao tiếp qua TCP socket (cổng 7001 - 7005)
# Chạy: python lecture8.py              (mặc định N_r = 3, N_w = 3)
#       python lecture8.py 2 4          (tự chọn N_r = 2, N_w = 4)
import json
import multiprocessing
import random
import socket
import socketserver
import sys
import threading
import time

HOST = "127.0.0.1"
PORTS = {1: 7001, 2: 7002, 3: 7003, 4: 7004, 5: 7005}
N, N_R, N_W = 5, 3, 3       # Thỏa mãn N_r + N_w > N (3 + 3 > 5) và N_w > N/2 (3 > 2.5)
GOSSIP_INTERVAL = 2         # Mỗi server gossip 2 giây một lần

# In log ra ngay để thứ tự log của các tiến trình không bị đảo
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)


def check_quorum(n_r, n_w):
    # Hai luật của Gifford. Cấu hình vi phạm bị từ chối ngay từ đầu
    if not (1 <= n_r <= N and 1 <= n_w <= N):
        raise ValueError(f"N_r và N_w phải nằm trong khoảng 1 đến {N}")
    if n_r + n_w <= N:
        raise ValueError(f"Vi phạm N_r + N_w > N: {n_r} + {n_w} <= {N}, có thể đọc phải dữ liệu cũ")
    if n_w <= N / 2:
        raise ValueError(f"Vi phạm N_w > N/2: {n_w} <= {N / 2}, hai lần ghi có thể không giao nhau")


def send_request(server_id, request):
    # Gửi 1 request JSON qua TCP và chờ phản hồi. Trả về None nếu server không phản hồi
    try:
        with socket.create_connection((HOST, PORTS[server_id]), timeout=2) as sock:
            sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
            with sock.makefile("r", encoding="utf-8") as f:
                line = f.readline()
        return json.loads(line) if line else None
    except OSError:
        return None


# ==================== SERVER BẢN SAO (mỗi server là 1 tiến trình) ====================
class ReplicaServer:
    def __init__(self, server_id, gossip_interval):
        self.server_id = server_id
        self.gossip_interval = gossip_interval
        self.store = {}     # key -> {"val": giá trị, "ver": version, "is_tombstone": bool}
        self.lock = threading.Lock()

    def handle(self, req):
        with self.lock:
            if req["type"] == "GET_VERSION":
                return {"ver": self.store.get(req["key"], {"ver": 0})["ver"]}
            if req["type"] == "WRITE":      # Ghi dữ liệu hoặc ghi Tombstone
                self.store[req["key"]] = req["item"]
                return {"ack": True}
            if req["type"] == "READ":       # Trả về cả Tombstone để client so sánh version
                return {"item": self.store.get(req["key"])}
            if req["type"] == "SYNC":
                # Push: nhận dữ liệu của server khởi động. Pull: trả lại dữ liệu của mình
                self._merge(req["store"], req["from"], "push")
                return {"store": self.store}
        return {"error": "Yêu cầu không hợp lệ"}

    def _merge(self, incoming, source_id, direction):
        # Giữ bản ghi có version cao hơn, kể cả khi đó là Tombstone
        for key, item in incoming.items():
            if item["ver"] > self.store.get(key, {"ver": 0})["ver"]:
                self.store[key] = item
                state = "Tombstone" if item["is_tombstone"] else f"Val='{item['val']}'"
                print(f"🔄 [GOSSIP] S{source_id} -> S{self.server_id} ({direction}): "
                      f"S{self.server_id} cập nhật Key='{key}' {state} (Version {item['ver']})")

    def gossip_loop(self):
        # Định kỳ chọn ngẫu nhiên 1 server khác và trao đổi Push-Pull
        while True:
            time.sleep(self.gossip_interval)
            peer = random.choice([p for p in PORTS if p != self.server_id])
            with self.lock:
                snapshot = dict(self.store)
            # Không giữ khóa khi chờ mạng, tránh deadlock khi 2 server gossip với nhau
            resp = send_request(peer, {"type": "SYNC", "from": self.server_id, "store": snapshot})
            if resp:
                with self.lock:
                    self._merge(resp["store"], peer, "pull")


def run_replica(server_id, ready, gossip_interval=GOSSIP_INTERVAL):
    replica = ReplicaServer(server_id, gossip_interval)

    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            try:
                line = self.rfile.readline()
                if line:
                    resp = replica.handle(json.loads(line))
                    self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))
            except ConnectionError:
                pass    # Bên gửi bị tắt đột ngột, bỏ qua request này

    with socketserver.ThreadingTCPServer((HOST, PORTS[server_id]), Handler) as server:
        threading.Thread(target=replica.gossip_loop, daemon=True).start()
        print(f"[S{server_id}] Đang lắng nghe tại {HOST}:{PORTS[server_id]}")
        ready.set()
        server.serve_forever()


# ==================== CLIENT PROXY THEO QUORUM ====================
class QuorumClient:
    def _ask_quorum(self, request, size):
        # Hỏi các server theo thứ tự ngẫu nhiên cho tới khi đủ quorum, bỏ qua server bị hỏng
        responses = {}
        for server_id in random.sample(list(PORTS), len(PORTS)):
            resp = send_request(server_id, request)
            if resp is None:
                print(f"  !! Server S{server_id} không phản hồi, chuyển sang server khác")
                continue
            responses[server_id] = resp
            if len(responses) == size:
                return responses
        return None

    def _write_item(self, key, value, tombstone, n_w):
        # Version mới = version lớn nhất trong Write Quorum + 1.
        # Vì N_w > N/2 nên quorum này luôn chứa server giữ bản ghi mới nhất.
        versions = self._ask_quorum({"type": "GET_VERSION", "key": key}, n_w)
        if versions is None:
            print(f"❌ [WRITE FAILED] Không đủ {n_w} server cho Write Quorum.")
            return None
        ver = max(r["ver"] for r in versions.values()) + 1
        item = {"val": value, "ver": ver, "is_tombstone": tombstone}
        acks = 0
        for server_id in versions:
            if send_request(server_id, {"type": "WRITE", "key": key, "item": item}):
                acks += 1
                action = "tạo Tombstone" if tombstone else "ghi nhận Write ACK"
                print(f"  -> Server S{server_id} {action} (Version {ver})")
        if acks < n_w:
            print(f"❌ [WRITE FAILED] Chỉ nhận được {acks}/{n_w} ACK.")
            return None
        print(f"✅ [{'DELETE' if tombstone else 'WRITE'} SUCCESS] Nhận đủ {acks}/{n_w} ACK.")
        return ver

    def write(self, key, value, n_w):
        print(f"\n[CLIENT WRITE] Key='{key}', Val='{value}', N_w = {n_w}")
        return self._write_item(key, value, False, n_w)

    def delete(self, key, n_w):
        print(f"\n[CLIENT DELETE] Key='{key}', N_w = {n_w}")
        return self._write_item(key, None, True, n_w)

    def read(self, key, n_r):
        print(f"\n[CLIENT READ] Key='{key}', N_r = {n_r}")
        responses = self._ask_quorum({"type": "READ", "key": key}, n_r)
        if responses is None:
            print(f"❌ [READ FAILED] Không đủ {n_r} server cho Read Quorum.")
            return None
        for server_id, resp in responses.items():
            item = resp["item"]
            if item is None:
                print(f"  <- Server S{server_id} trả về: Chưa có dữ liệu")
            elif item["is_tombstone"]:
                print(f"  <- Server S{server_id} trả về: Tombstone (Version {item['ver']})")
            else:
                print(f"  <- Server S{server_id} trả về: Val='{item['val']}' (Version {item['ver']})")
        found = [r["item"] for r in responses.values() if r["item"]]
        if not found:
            print("❌ [READ RESULT] Không tìm thấy dữ liệu.")
            return None
        newest = max(found, key=lambda item: item["ver"])
        if newest["is_tombstone"]:
            print(f"❌ [READ RESULT] Dữ liệu đã bị xóa (Tombstone Version {newest['ver']}).")
            return None
        print(f"✅ [READ SUCCESS] Giá trị mới nhất: '{newest['val']}' (Version {newest['ver']})")
        return newest["val"]


def stale_servers(key, ver):
    # Danh sách server chưa có version mới nhất của key
    result = []
    for server_id in PORTS:
        resp = send_request(server_id, {"type": "GET_VERSION", "key": key})
        if resp is None or resp["ver"] < ver:
            result.append(server_id)
    return result


def wait_converged(key, ver, timeout=60):
    # Chờ gossip lan truyền version mới nhất tới cả 5 server
    stale = stale_servers(key, ver)
    print(f"\n[SYSTEM] Server chưa có Version {ver}: {', '.join(f'S{s}' for s in stale) or 'không có'}. Chờ gossip...")
    start = time.time()
    while stale and time.time() - start < timeout:
        time.sleep(0.2)
        stale = stale_servers(key, ver)
    if stale:
        print("[SYSTEM] Hết thời gian chờ, hệ thống chưa hội tụ.")
    else:
        print(f"[SYSTEM] Cả {N} server đã hội tụ ở Version {ver}.")
    return not stale


def start_cluster(gossip_interval=GOSSIP_INTERVAL):
    procs = {}
    for server_id in PORTS:
        ready = multiprocessing.Event()
        p = multiprocessing.Process(target=run_replica, args=(server_id, ready, gossip_interval), daemon=True)
        p.start()
        procs[server_id] = p
        if not ready.wait(timeout=15):
            sys.exit(f"Không khởi động được S{server_id} (kiểm tra cổng {PORTS[server_id]}).")
    return procs


if __name__ == "__main__":
    print("=== LAB LECTURE 08: QUORUM & GOSSIP ANTI-ENTROPY ===")
    if len(sys.argv) == 3:
        N_R, N_W = int(sys.argv[1]), int(sys.argv[2])
    try:
        check_quorum(N_R, N_W)
    except ValueError as err:
        sys.exit(f"Cấu hình quorum không hợp lệ: {err}")
    print(f"Cấu hình: N = {N}, N_r = {N_R}, N_w = {N_W}")
    procs = start_cluster()
    client = QuorumClient()

    # 1. Ghi vào Write Quorum rồi đọc ngay bằng Read Quorum
    ver = client.write("user1", "Bob", N_W)
    client.read("user1", N_R)
    # 2. Gossip lan truyền dữ liệu tới các server còn lại
    wait_converged("user1", ver)

    # 3. Xóa bằng Tombstone rồi đọc lại
    ver = client.delete("user1", N_W)
    client.read("user1", N_R)
    # 4. Gossip lan truyền Tombstone, dữ liệu cũ không sống lại
    wait_converged("user1", ver)

    for p in procs.values():
        p.terminate()
    print("\n=== KẾT THÚC MÔ PHỎNG ===")
