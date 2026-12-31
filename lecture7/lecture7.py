# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lecture 7 (Client-Centric Consistency Session Proxy)
# 3 server bản sao đồng bộ với nhau có độ trễ mạng. Proxy đảm bảo Read-Your-Writes và Monotonic Reads
import threading
import time

# Độ trễ mạng (giây) khi một server gửi bản ghi mới cho server khác
NETWORK_DELAY = {(1, 2): 1.5, (1, 3): 3.0, (2, 1): 1.5, (2, 3): 2.0, (3, 1): 3.0, (3, 2): 2.0}


def is_vector_ge(v_server, v_client):
    # Kiểm tra v_server >= v_client trên mọi thành phần
    return all(s >= c for s, c in zip(v_server, v_client))


def merge(v1, v2):
    return [max(a, b) for a, b in zip(v1, v2)]


# Định nghĩa 3 Server bản sao (Replicas)
class ReplicaServer:
    def __init__(self, server_id, delays=NETWORK_DELAY):
        self.server_id = server_id
        self.delays = delays
        self.peers = []
        self.store = {}                 # key -> (dấu thời gian, value)
        self.log = []                   # Mọi bản ghi server đã có, dùng để gửi phần còn thiếu cho server khác
        self.version_vector = [0, 0, 0] # Phần tử i = số bản ghi gốc từ S(i+1) mà server này đã có
        self.clock = 0                  # Đồng hồ Lamport, để mọi server chọn cùng một giá trị cuối
        self.lock = threading.Lock()

    def write(self, key, value):
        with self.lock:
            self.clock += 1
            seq = self.version_vector[self.server_id - 1] + 1
            self._apply({"origin": self.server_id, "seq": seq, "stamp": (self.clock, self.server_id),
                         "key": key, "value": value})
            vector = list(self.version_vector)
        # Gửi cho các server khác ở chế độ nền, tới nơi sau khoảng độ trễ mạng
        for peer in self.peers:
            timer = threading.Timer(self.delays[self.server_id, peer.server_id], self._propagate, args=(peer,))
            timer.daemon = True
            timer.start()
        return f"W{self.server_id}.{seq}", vector

    def read(self, key):
        with self.lock:
            stamp_value = self.store.get(key)
            return stamp_value[1] if stamp_value else None, list(self.version_vector)

    def vector(self):
        with self.lock:
            return list(self.version_vector)

    def missing_writes(self, vector):
        # Các bản ghi mà server có trạng thái `vector` chưa nhận được
        with self.lock:
            return [w for w in self.log if w["seq"] > vector[w["origin"] - 1]]

    def apply_writes(self, writes):
        # Chỉ nhận bản ghi kế tiếp của mỗi server gốc, nên không bao giờ bị sót hoặc lặp
        applied = []
        with self.lock:
            for w in writes:
                if w["seq"] == self.version_vector[w["origin"] - 1] + 1:
                    self._apply(w)
                    applied.append(f"W{w['origin']}.{w['seq']}")
        return applied

    def _apply(self, w):
        self.log.append(w)
        self.version_vector[w["origin"] - 1] = w["seq"]
        self.clock = max(self.clock, w["stamp"][0])
        if w["key"] not in self.store or w["stamp"] > self.store[w["key"]][0]:
            self.store[w["key"]] = (w["stamp"], w["value"])

    def _propagate(self, peer):
        applied = peer.apply_writes(self.missing_writes(peer.vector()))
        if applied:
            print(f"🌐 [NETWORK] S{self.server_id} -> S{peer.server_id}: {', '.join(applied)} tới nơi. "
                  f"S{peer.server_id} Vector: {peer.vector()}")


# Lớp Client Session Proxy quản lý tính nhất quán hướng khách hàng (mỗi client có 1 proxy)
class SessionProxy:
    def __init__(self, name, replicas):
        self.name = name
        self.replicas = replicas  # Danh sách [S1, S2, S3]
        self.v_read = [0, 0, 0]   # Vector theo dõi các lần đọc trước đó của client
        self.v_write = [0, 0, 0]  # Vector theo dõi các lần ghi trước đó của client
        self.lock = threading.Lock()

    def client_write(self, key, value, target_server_id):
        with self.lock:
            target = self.replicas[target_server_id - 1]
            print(f"\n[{self.name}] Write (Key='{key}', Val='{value}') -> Server S{target_server_id}")
            # Server phải có đủ những gì client đã thấy, để bản ghi mới được xếp sau các bản ghi đó
            self._ensure_fresh(target)
            write_id, vector = target.write(key, value)
            self.v_write[target_server_id - 1] = vector[target_server_id - 1]
            print(f"[S{target_server_id}] Write {write_id} ACK. Server Vector: {vector} | Client V_write: {self.v_write}")

    def client_read(self, key, target_server_id):
        with self.lock:
            target = self.replicas[target_server_id - 1]
            print(f"\n[{self.name}] Read (Key='{key}') -> Server S{target_server_id}. Server Vector: {target.vector()}")
            self._ensure_fresh(target)
            value, vector = target.read(key)
            self.v_read = merge(self.v_read, vector)
            print(f"✅ [PROXY] S{target_server_id} trả về '{value}' | Client V_read: {self.v_read}")
            return value

    def _ensure_fresh(self, target):
        # Server Vector phải >= V_write (Read-Your-Writes) và >= V_read (Monotonic Reads)
        vector = target.vector()
        violated = [f"{name} {v}" for name, v in (("V_write", self.v_write), ("V_read", self.v_read))
                    if not is_vector_ge(vector, v)]
        if not violated:
            return
        print(f"⚠️ [PROXY] Validation Failed! S{target.server_id} {vector} < Client {' và '.join(violated)}")
        required = merge(self.v_read, self.v_write)
        # Yêu cầu của client bị giữ lại (stall) cho tới khi server có đủ các bản ghi còn thiếu
        print(f"⏸️ [PROXY] Tạm giữ yêu cầu, S{target.server_id} cần đạt tối thiểu {required}")
        for source in self.replicas:
            if source is target or is_vector_ge(target.vector(), required):
                continue
            applied = target.apply_writes(source.missing_writes(target.vector()))
            if applied:
                print(f"🔄 [PROXY] Lấy {', '.join(applied)} từ S{source.server_id} -> áp dụng vào S{target.server_id}. "
                      f"Server Vector mới: {target.vector()}")


def create_replicas(delays=NETWORK_DELAY):
    servers = [ReplicaServer(i, delays) for i in (1, 2, 3)]
    for s in servers:
        s.peers = [p for p in servers if p is not s]
    return servers


def show_replicas(servers, key):
    for s in servers:
        value, vector = s.read(key)
        print(f"  S{s.server_id}: '{value}' {vector}")


# --- CHƯƠNG TRÌNH CHÍNH MÔ PHỎNG KỊCH BẢN LAB ---
if __name__ == "__main__":
    print("=== KHỞI CHẠY MÔ PHỎNG LAB LECTURE 07: CLIENT-CENTRIC CONSISTENCY PROXY ===")
    servers = create_replicas()
    client1 = SessionProxy("CLIENT_1", servers)
    client2 = SessionProxy("CLIENT_2", servers)

    print("\n--- 1. Read-Your-Writes: ghi vào S1, đọc ngay ở S2 ---")
    client1.client_write("profile_name", "Alice", target_server_id=1)
    client1.client_read("profile_name", target_server_id=2)

    print("\n--- 2. Monotonic Reads: Client 2 chưa ghi gì, đọc ở S1 rồi đọc ở S3 ---")
    client2.client_read("profile_name", target_server_id=1)
    print(f"\n[SYSTEM] Nếu không có proxy, S3 sẽ trả về: '{servers[2].read('profile_name')[0]}'")
    client2.client_read("profile_name", target_server_id=3)

    print("\n--- 3. Độ trễ mạng: các bản sao lệch nhau rồi tự hội tụ ---")
    client1.client_write("profile_name", "Alice Nguyen", target_server_id=1)
    print("[SYSTEM] Ngay sau khi ghi:")
    show_replicas(servers, "profile_name")
    time.sleep(max(NETWORK_DELAY.values()) + 0.5)
    print("[SYSTEM] Sau khi bản ghi tới nơi:")
    show_replicas(servers, "profile_name")

    print("\n=== KẾT THÚC MÔ PHỎNG THÀNH CÔNG ===")
