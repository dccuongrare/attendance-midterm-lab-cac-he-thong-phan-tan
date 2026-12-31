# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lecture 2 (Communication & Naming)
# Phần 1: RPC tự viết trên TCP socket, gồm client stub, server stub và marshaling nhị phân
# Phần 2: định danh phẳng bằng mini-DHT (vòng Chord 6 node), mọi lời gọi giữa các node đều đi qua RPC stub
# Chạy: python lecture2.py
import itertools
import socket
import struct
import threading

M = 6                       # ID nằm trên vòng 0 .. 2^M - 1
RING = 2 ** M
SUCCESSOR_LIST = 2          # Số node kế tiếp được lưu thêm, để đi vòng qua node hỏng

TRACE = False               # Bật để in từng bước của một lời gọi RPC


def trace(text):
    if TRACE:
        print(f"    {text}")


# ==================== MARSHALING: đổi tham số thành chuỗi byte và ngược lại ====================
# Mỗi giá trị gồm 1 byte kiểu + nội dung, số nguyên theo thứ tự byte mạng (big-endian):
#   N = None | B = bool (1 byte) | I = số nguyên (8 byte) | S = chuỗi (độ dài 4 byte + UTF-8)
#   L = danh sách (số phần tử 4 byte + từng phần tử)
def marshal(value):
    if value is None:
        return b"N"
    if isinstance(value, bool):         # Phải xét trước int, vì bool là lớp con của int
        return b"B" + struct.pack("!?", value)
    if isinstance(value, int):
        return b"I" + struct.pack("!q", value)
    if isinstance(value, str):
        data = value.encode("utf-8")
        return b"S" + struct.pack("!I", len(data)) + data
    if isinstance(value, (list, tuple)):
        return b"L" + struct.pack("!I", len(value)) + b"".join(marshal(v) for v in value)
    raise TypeError(f"Không marshal được kiểu {type(value).__name__}")


def unmarshal(data):
    value, end = _unmarshal_at(data, 0)
    if end != len(data):
        raise ValueError("Thừa dữ liệu sau thông điệp")
    return value


def _unmarshal_at(data, pos):
    kind, pos = data[pos:pos + 1], pos + 1
    if kind == b"N":
        return None, pos
    if kind == b"B":
        return struct.unpack_from("!?", data, pos)[0], pos + 1
    if kind == b"I":
        return struct.unpack_from("!q", data, pos)[0], pos + 8
    if kind == b"S":
        end = pos + 4 + struct.unpack_from("!I", data, pos)[0]
        if end > len(data):
            raise ValueError("Chuỗi bị cắt cụt")
        return data[pos + 4:end].decode("utf-8"), end
    if kind == b"L":
        count, pos = struct.unpack_from("!I", data, pos)[0], pos + 4
        items = []
        for _ in range(count):
            item, pos = _unmarshal_at(data, pos)
            items.append(item)
        return items, pos
    raise ValueError(f"Kiểu dữ liệu không hợp lệ: {kind}")


# ==================== THÔNG ĐIỆP RPC: header 9 byte (loại, call_id, độ dài) + thân ====================
HEADER = struct.Struct("!BII")
REQUEST, REPLY, FAULT = 1, 2, 3
MAX_BODY = 64 * 1024


def send_message(sock, kind, call_id, body):
    sock.sendall(HEADER.pack(kind, call_id, len(body)) + body)


def recv_exact(sock, size):
    # TCP là luồng byte, một lần recv có thể chưa nhận đủ thông điệp
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Kết nối bị đóng giữa chừng")
        data += chunk
    return data


def recv_message(sock):
    kind, call_id, length = HEADER.unpack(recv_exact(sock, HEADER.size))
    if length > MAX_BODY:
        raise ValueError("Thông điệp quá lớn")
    return kind, call_id, recv_exact(sock, length)


class RpcUnreachable(Exception):
    """Không liên lạc được với server (sai địa chỉ, server đã tắt hoặc quá thời gian chờ)."""


class RpcFault(Exception):
    """Server đã nhận lời gọi nhưng báo lỗi khi thực hiện."""


# ==================== CLIENT STUB ====================
class ClientStub:
    # Mỗi phương thức trông như hàm cục bộ, bên trong là marshal -> gửi -> chờ -> unmarshal
    _call_ids = itertools.count(1)

    def __init__(self, address):
        self.address = tuple(address)

    def _call(self, method, *args):
        call_id = next(self._call_ids)
        body = marshal([method, *args])
        trace(f"[Client stub] 1. Gọi {method}{args} như hàm cục bộ")
        trace(f"[Client stub] 2. Marshal thành {len(body)} byte: {body[:20].hex(' ')} ...")
        try:
            with socket.create_connection(self.address, timeout=0.5) as sock:
                sock.settimeout(5)
                trace(f"[Client stub] 3. Gửi REQUEST call_id={call_id} tới {self.address}, chờ trả lời")
                send_message(sock, REQUEST, call_id, body)
                kind, reply_id, reply = recv_message(sock)
        except (OSError, ValueError) as err:
            raise RpcUnreachable(f"{self.address} không phản hồi") from err
        if reply_id != call_id:
            raise RpcFault("Trả lời không khớp call_id")
        result = unmarshal(reply)
        if kind == FAULT:
            trace(f"[Client stub] 7. Nhận FAULT call_id={reply_id} -> ném ngoại lệ cho nơi gọi")
            raise RpcFault(result)
        trace(f"[Client stub] 7. Nhận REPLY call_id={reply_id}, unmarshal -> trả về {result}")
        return result

    def find(self, target, path):
        return self._call("find", target, path)

    def next_hops(self, target):
        return self._call("next_hops", target)

    def deliver(self, to, sender, content):
        return self._call("deliver", to, sender, content)

    def moved(self, node_id, ip, port):
        return self._call("moved", node_id, ip, port)


# ==================== SERVER STUB (SKELETON) ====================
class ServerStub:
    # Nhận byte từ mạng, unmarshal, gọi đúng hàm của đối tượng thật rồi marshal kết quả gửi lại
    def __init__(self, name, address, methods):
        self.name = name
        self.methods = methods      # Chỉ các hàm có trong bảng này mới gọi được từ xa
        self.sock = socket.create_server(address)
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return      # Socket đã đóng: node đổi địa chỉ hoặc bị tắt
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        try:
            with conn:
                conn.settimeout(5)
                kind, call_id, body = recv_message(conn)
                if kind == REQUEST:
                    send_message(conn, *self._dispatch(call_id, body))
        except (OSError, ValueError):
            pass            # Client ngắt kết nối hoặc gửi sai định dạng

    def _dispatch(self, call_id, body):
        try:
            method, *args = unmarshal(body)
            trace(f"[Server stub {self.name}] 4. Nhận REQUEST call_id={call_id}, unmarshal -> {method}{tuple(args)}")
            if method not in self.methods:
                raise LookupError(f"Không có thủ tục '{method}'")
            trace(f"[Server stub {self.name}] 5. Gọi hàm thật {method}()")
            reply = marshal(self.methods[method](*args))
            trace(f"[Server stub {self.name}] 6. Marshal kết quả thành {len(reply)} byte, gửi REPLY")
            return REPLY, call_id, reply
        except Exception as err:    # Lỗi phía server được gửi về client thay vì làm sập server
            trace(f"[Server stub {self.name}] 6. Lỗi: {err}. Gửi FAULT")
            return FAULT, call_id, marshal(str(err))

    def close(self):
        self.sock.close()


# ==================== NODE CỦA VÒNG CHORD ====================
def distance(a, b):
    # Khoảng cách từ a tới b theo chiều kim đồng hồ trên vòng ID
    return (b - a) % RING


class DHTNode:
    def __init__(self, node_id, ip, port):
        self.node_id = node_id      # ID phẳng, không đổi trong suốt vòng đời của node
        self.finger_table = []      # finger[i] = ID của successor(node_id + 2^i)
        self.successors = []        # Các node đứng ngay sau trên vòng
        self.contacts = {}          # Địa chỉ của các node trong hai danh sách trên
        self.inbox = []
        self.lock = threading.Lock()
        self._listen(ip, port)

    def _listen(self, ip, port):
        self.address = (ip, port)
        self.server = ServerStub(f"Node {self.node_id}", self.address, {
            "find": self.find, "next_hops": self.next_hops, "deliver": self.deliver, "moved": self.moved})

    # ---------- Finger table cho phân giải tên phẳng O(log N) ----------
    def build_finger_table(self, members):
        # members: danh sách {ID: địa chỉ} chỉ dùng lúc khởi tạo vòng
        ids = sorted(members)

        def successor(key):
            return min(ids, key=lambda i: distance(key, i))

        self.finger_table = [successor((self.node_id + 2 ** i) % RING) for i in range(M)]
        others = sorted((i for i in ids if i != self.node_id), key=lambda i: distance(self.node_id, i))
        self.successors = others[:SUCCESSOR_LIST]
        # Chỉ lưu địa chỉ của các node cần biết, không lưu cả vòng
        self.contacts = {i: tuple(members[i]) for i in {*self.finger_table, *self.successors} if i != self.node_id}

    # ---------- Các thủ tục gọi được từ xa ----------
    def next_hops(self, target):
        # Các node nên hỏi tiếp, xa nhất mà chưa vượt quá target đứng trước (khoảng cách giảm khoảng một nửa)
        if target == self.node_id:
            return [[self.node_id, *self.address]]
        with self.lock:
            contacts = dict(self.contacts)
        limit = distance(self.node_id, target)
        ids = [i for i in contacts if distance(self.node_id, i) <= limit]
        return [[i, *contacts[i]] for i in sorted(ids, key=lambda i: distance(self.node_id, i), reverse=True)]

    def find(self, target, path):
        # Phân giải ĐỆ QUY: node này tự gọi RPC tới node kế tiếp và chờ kết quả cuối cùng
        path = path + [self.node_id]
        if target == self.node_id:
            return [*self.address, path]
        for node_id, ip, port in self.next_hops(target):
            try:
                return ClientStub((ip, port)).find(target, path)
            except RpcUnreachable:
                print(f"[Node {self.node_id}] Node {node_id} không phản hồi, thử node gần hơn trong finger table")
        return [None, None, path]

    def deliver(self, to, sender, content):
        if to != self.node_id:      # Địa chỉ này đã thuộc về node khác
            return False
        self.inbox.append(content)
        print(f"[Node {self.node_id}] Received message from Node {sender}: {content}")
        return True

    def moved(self, node_id, ip, port):
        if node_id == self.node_id:
            return True             # Thông báo đã đi hết một vòng
        with self.lock:
            if node_id in self.contacts:
                self.contacts[node_id] = (ip, port)
                print(f"[Node {self.node_id}] Finger table updated: ID {node_id} -> {(ip, port)}")
        self._forward_moved(node_id, ip, port)
        return True

    # ---------- Các hàm dùng tại chỗ ----------
    def resolve_iterative(self, target):
        # Phân giải LẶP: node hỏi chỉ nhận về "nên hỏi ai tiếp", rồi tự gọi RPC tới node đó
        hops, path = self.next_hops(target), [self.node_id]
        while hops:
            node_id, ip, port = hops.pop(0)
            try:
                answer = ClientStub((ip, port)).next_hops(target)
            except RpcUnreachable:
                print(f"[Node {self.node_id}] Node {node_id} không phản hồi, thử node khác")
                continue
            path.append(node_id)
            print(f"[Node {self.node_id}] Hỏi Node {node_id} về ID {target} -> "
                  + (f"chính là node cần tìm, địa chỉ {(ip, port)}" if node_id == target
                     else f"hãy hỏi Node {answer[0][0]}" if answer else "không biết"))
            if node_id == target:
                return (ip, port), path
            hops = answer
        return None, path

    def resolve_and_send(self, target_id, message):
        # Người gửi chỉ biết ID phẳng của người nhận, địa chỉ được phân giải qua DHT
        ip, port, path = self.find(target_id, [])
        route = " -> ".join(map(str, path))
        if ip is None:
            print(f"[Node {self.node_id}] Cannot resolve ID {target_id} (đường đi: {route}).")
            return False
        print(f"[Node {self.node_id}] Resolved ID {target_id} to Address {(ip, port)} "
              f"sau {len(path) - 1} bước nhảy: {route}")
        try:
            delivered = ClientStub((ip, port)).deliver(target_id, self.node_id, message)
        except (RpcUnreachable, RpcFault):
            delivered = False
        if not delivered:
            print(f"[Node {self.node_id}] Không gửi được tin tới Node {target_id}.")
        return delivered

    def move(self, ip, port):
        old = self.address
        self.stop()
        self._listen(ip, port)
        print(f"[Node {self.node_id}] Đổi địa chỉ {old} -> {self.address}, tự thông báo cho vòng")
        self._forward_moved(self.node_id, ip, port)

    def _forward_moved(self, node_id, ip, port):
        # Chuyển tiếp cho node kế tiếp còn sống
        for successor in self.successors:
            try:
                ClientStub(self.contacts[successor]).moved(node_id, ip, port)
                return
            except (RpcUnreachable, RpcFault):
                continue

    def stop(self):
        self.server.close()


def create_ring(addresses):
    nodes = {i: DHTNode(i, *address) for i, address in addresses.items()}
    for node in nodes.values():
        node.build_finger_table(addresses)
    return nodes


if __name__ == "__main__":
    nodes = create_ring({i: ("127.0.0.1", 5000 + i) for i in (4, 5, 12, 20, 28, 36)})

    print("=== PHẦN 1: RPC STUB ===")
    print("--- 1.1 Vết đầy đủ của một lời gọi RPC ---")
    TRACE = True
    stub = ClientStub(nodes[12].address)
    print(f"[Client] Kết quả: {stub.deliver(12, 4, 'Xin chào qua RPC')}")
    print("\n--- 1.2 Gọi thủ tục không tồn tại: server báo lỗi về, không bị sập ---")
    try:
        stub._call("delete_all")
    except RpcFault as err:
        print(f"[Client] Bắt được RpcFault: {err}")
    TRACE = False
    print("\n--- 1.3 Server không hoạt động: client nhận lỗi khác với lỗi của thủ tục ---")
    try:
        ClientStub(("127.0.0.1", 5999)).next_hops(12)
    except RpcUnreachable as err:
        print(f"[Client] Bắt được RpcUnreachable: {err}")

    print("\n=== PHẦN 2: PHÂN GIẢI ĐỊNH DANH PHẲNG QUA RPC ===")
    print(f"Vòng Chord: {sorted(nodes)} (không gian ID 0..{RING - 1})")
    for i in (4, 20):
        fingers = ", ".join(f"+{2 ** k} -> {f}" for k, f in enumerate(nodes[i].finger_table))
        print(f"[Node {i}] Finger table: {fingers}")

    print("\n--- 2.1 Phân giải lặp (iterative): Node 4 tự hỏi từng node ---")
    address, path = nodes[4].resolve_iterative(28)
    print(f"[Node 4] ID 28 = {address}, đường đi: {' -> '.join(map(str, path))}")

    print("\n--- 2.2 Phân giải đệ quy (recursive) rồi gửi tin ---")
    nodes[4].resolve_and_send(12, "Hello from Node 4! Implementing Flat Naming.")
    nodes[4].resolve_and_send(28, "Hello Node 28!")

    print("\n--- 2.3 Node 12 đổi địa chỉ, ID giữ nguyên ---")
    nodes[12].move("127.0.0.1", 6012)
    nodes[4].resolve_and_send(12, "Hello again! I found you on the new address.")
    nodes[20].resolve_and_send(12, "Node 20 found you too.")

    print("\n--- 2.4 Node 20 hỏng, các node khác tự đi đường vòng ---")
    nodes[20].stop()
    nodes[4].resolve_and_send(28, "Node 20 is down, but I can still reach you.")
    nodes[4].resolve_and_send(20, "Are you there?")

    for node in nodes.values():
        node.stop()
