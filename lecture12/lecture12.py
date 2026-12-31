# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lab (Lecture 12): Distributed File System (NFS/HDFS) Simulator
# 1 tiến trình Server (cổng 7200) và 3 tiến trình Client giao tiếp qua TCP socket
# Mỗi DataNode là một thư mục trong hdfs_data/, mỗi chunk là một file
import hashlib
import json
import multiprocessing
import os
import shutil
import socket
import socketserver
import sys
import threading
import time

HOST, PORT = "127.0.0.1", 7200
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hdfs_data")
DATANODES = [1, 2, 3]
REPLICATION = 2         # Mỗi chunk có 2 bản trên 2 DataNode khác nhau
CHUNK_SIZE = 16         # Byte. HDFS thật dùng 64 - 128 MB
ATTR_TTL = 2.0          # Giây. Trong thời gian này client tin bộ nhớ đệm, không hỏi server
HEARTBEAT = 0.3         # Chu kỳ kiểm tra DataNode

# In log ra ngay để thứ tự log của các tiến trình không bị đảo
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)


class DFSError(Exception):
    pass


# ==================== HDFS: CHUNK VÀ DATANODE ====================
class HDFSMaster:
    def __init__(self, data_dir):
        self.data_dir = data_dir
        shutil.rmtree(data_dir, ignore_errors=True)     # Xóa dữ liệu của lần chạy trước
        for node in DATANODES:
            os.makedirs(self._node_dir(node))
        self.online = set(DATANODES)
        self.chunk_map = {}         # chunk_id -> danh sách DataNode đang giữ
        self.next_chunk = 104

    def _node_dir(self, node):
        return os.path.join(self.data_dir, f"DataNode_{node}")

    def _chunk_path(self, node, chunk_id):
        return os.path.join(self._node_dir(node), f"chunk_{chunk_id}")

    def _pick_nodes(self, count, exclude=()):
        # Ưu tiên DataNode đang giữ ít chunk nhất
        load = {n: sum(n in nodes for nodes in self.chunk_map.values()) for n in self.online - set(exclude)}
        return sorted(load, key=lambda n: (load[n], n))[:count]

    def store(self, data):
        # Cắt dữ liệu thành chunk, ghi mỗi chunk vào 2 DataNode
        self.check_datanodes()      # Không ghi vào DataNode vừa hỏng mà chưa kịp phát hiện
        chunk_ids = []
        for i in range(0, len(data), CHUNK_SIZE):
            nodes = self._pick_nodes(REPLICATION)
            if not nodes:
                raise DFSError("Không còn DataNode nào hoạt động")
            for node in nodes:
                with open(self._chunk_path(node, self.next_chunk), "wb") as f:
                    f.write(data[i:i + CHUNK_SIZE])
            self.chunk_map[self.next_chunk] = nodes
            chunk_ids.append(self.next_chunk)
            self.next_chunk += 1
        return chunk_ids

    def load(self, chunk_ids):
        # Đọc từng chunk từ bản sao đầu tiên còn đọc được
        parts, sources = [], []
        for chunk_id in chunk_ids:
            for node in self.chunk_map[chunk_id]:
                try:
                    with open(self._chunk_path(node, chunk_id), "rb") as f:
                        parts.append(f.read())
                    sources.append(f"{chunk_id}@DataNode_{node}")
                    break
                except OSError:
                    continue    # DataNode này vừa hỏng, thử bản sao khác
            else:
                raise DFSError(f"Mất toàn bộ bản sao của chunk {chunk_id}")
        return b"".join(parts), sources

    def delete(self, chunk_ids):
        for chunk_id in chunk_ids:
            for node in self.chunk_map.pop(chunk_id):
                try:
                    os.remove(self._chunk_path(node, chunk_id))
                except OSError:
                    pass

    def check_datanodes(self):
        for node in sorted(self.online):
            if not os.path.isdir(self._node_dir(node)):
                self._handle_failure(node)

    def _handle_failure(self, failed_node):
        # Chép lại các chunk từng nằm trên DataNode hỏng để đủ 2 bản
        self.online.discard(failed_node)
        print(f"[HDFS_MASTER] DataNode_{failed_node} failed!")
        for chunk_id, nodes in self.chunk_map.items():
            if failed_node not in nodes:
                continue
            nodes.remove(failed_node)
            target = self._pick_nodes(1, exclude=nodes)
            if not nodes:
                print(f"[HDFS_MASTER] Chunk {chunk_id} đã mất toàn bộ bản sao!")
            elif not target:
                print(f"[HDFS_MASTER] Chunk {chunk_id} chỉ còn {len(nodes)} bản, không còn DataNode trống")
            else:
                shutil.copyfile(self._chunk_path(nodes[0], chunk_id), self._chunk_path(target[0], chunk_id))
                nodes.append(target[0])
                print(f"[HDFS_MASTER] Re-replicating Chunk {chunk_id} from DataNode_{nodes[0]} "
                      f"to DataNode_{target[0]} ({len(nodes)}x restored).")

    def report(self):
        return ", ".join(f"{c}->{nodes}" for c, nodes in self.chunk_map.items())


# ==================== SERVER: VFS VÀ METADATA ====================
class DFSServer:
    def __init__(self, data_dir=DATA_DIR):
        self.master = HDFSMaster(data_dir)
        self.handles = {}       # Bảng tra cứu VFS: đường dẫn -> file handle
        self.vfs_table = {}     # file handle -> {"path", "mtime", "size", "chunks"}
        self.lock = threading.Lock()

    def create(self, path, text):
        # File handle là định danh do server cấp, client dùng thay cho đường dẫn
        salt = 0
        while (fh := "0x" + hashlib.md5(f"{path}{salt or ''}".encode()).hexdigest()[:6].upper()) in self.vfs_table:
            salt += 1
        self.handles[path] = fh
        self.vfs_table[fh] = {"path": path, "mtime": 0, "size": 0, "chunks": []}
        self._write(fh, text)

    def _write(self, fh, text):
        # Ghi xong chunk mới rồi mới đổi metadata và xóa chunk cũ
        inode, data = self.vfs_table[fh], text.encode("utf-8")
        old_chunks, inode["chunks"] = inode["chunks"], self.master.store(data)
        inode["size"] = len(data)
        inode["mtime"] = max(int(time.time() * 1000), inode["mtime"] + 1)   # Mili giây, luôn tăng
        self.master.delete(old_chunks)
        print(f"[HDFS_MASTER] {inode['path']} = {len(data)} byte, "
              f"{len(inode['chunks'])} chunk. Vị trí: {self.master.report()}")

    def _attrs(self, fh):
        return {"mtime": self.vfs_table[fh]["mtime"], "size": self.vfs_table[fh]["size"]}

    def handle(self, req):
        op, fh = req.get("op"), req.get("fh")
        with self.lock:
            print(f"[SERVER] RPC {op}({req.get('path') or fh}) từ CLIENT_{req.get('client')}")
            if op == "LOOKUP":
                if req["path"] not in self.handles:
                    raise DFSError(f"Không tìm thấy {req['path']}")
                return {"fh": self.handles[req["path"]]}
            if fh not in self.vfs_table:
                raise DFSError(f"File handle {fh} không hợp lệ")
            if op == "GETATTR":
                return self._attrs(fh)
            if op == "READ":
                data, sources = self.master.load(self.vfs_table[fh]["chunks"])
                print(f"[SERVER] Đọc chunk {', '.join(sources)}")
                return {**self._attrs(fh), "data": data.decode("utf-8")}
            if op == "WRITE":
                self._write(fh, req["data"])
                return self._attrs(fh)
            raise DFSError(f"Lệnh {op} không được hỗ trợ")

    def heartbeat_loop(self):
        while True:
            time.sleep(HEARTBEAT)
            with self.lock:
                self.master.check_datanodes()


def run_server(ready):
    dfs = DFSServer()
    dfs.create("/docs/file.txt", "Noi dung ban dau cua file.txt, version 1")

    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            try:
                for line in self.rfile:
                    try:
                        resp = dfs.handle(json.loads(line))
                    except (DFSError, KeyError, ValueError) as err:
                        resp = {"error": str(err)}
                    self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))
            except ConnectionError:
                pass

    with socketserver.ThreadingTCPServer((HOST, PORT), Handler) as server:
        threading.Thread(target=dfs.heartbeat_loop, daemon=True).start()
        print(f"[SERVER] VFS/Metadata Server đang lắng nghe tại {HOST}:{PORT}")
        ready.set()
        server.serve_forever()


# ==================== CLIENT: BỘ NHỚ ĐỆM CLOSE-TO-OPEN ====================
class DFSClient:
    def __init__(self, client_id):
        self.client_id = client_id
        self.conn = socket.create_connection((HOST, PORT)).makefile("rw", encoding="utf-8")
        self.attribute_cache = {}   # fh -> {"mtime", "expires"}
        self.data_cache = {}        # fh -> nội dung file
        self.dirty = {}             # fh -> nội dung đã ghi nhưng chưa close

    def log(self, text):
        print(f"[CLIENT_{self.client_id}] {text}")

    def _rpc(self, op, **args):
        self.conn.write(json.dumps({"op": op, "client": self.client_id, **args}) + "\n")
        self.conn.flush()
        resp = json.loads(self.conn.readline())
        if "error" in resp:
            raise DFSError(resp["error"])
        return resp

    def _cache_attrs(self, fh, mtime):
        # Dữ liệu đệm chỉ còn dùng được khi mtime không đổi
        cached = self.attribute_cache.get(fh)
        if cached and cached["mtime"] != mtime:
            self.data_cache.pop(fh, None)
        self.attribute_cache[fh] = {"mtime": mtime, "expires": time.monotonic() + ATTR_TTL}

    def lookup(self, path):
        fh = self._rpc("LOOKUP", path=path)["fh"]
        self.log(f"LOOKUP path='{path}' -> Obtained FileHandle {fh}.")
        return fh

    def open_file(self, fh):
        # Close-to-open: mỗi lần open đều hỏi lại server, không dùng thuộc tính trong bộ nhớ đệm
        mtime = self._rpc("GETATTR", fh=fh)["mtime"]
        self._cache_attrs(fh, mtime)
        self.log(f"OPEN -> Fetched Attributes (mtime={mtime}). Cached locally.")

    def read_file(self, fh):
        if fh in self.dirty:
            return self.dirty[fh]
        cached = self.attribute_cache[fh]
        if time.monotonic() >= cached["expires"]:
            old, mtime = cached["mtime"], self._rpc("GETATTR", fh=fh)["mtime"]
            self._cache_attrs(fh, mtime)
            if mtime != old:
                self.log(f"READ -> TTL expired. Re-validated mtime ({mtime} != {old}). Local cache invalidated!")
            else:
                self.log(f"READ -> TTL expired. Re-validated mtime ({mtime}), không đổi. Gia hạn bộ nhớ đệm.")
        if fh in self.data_cache:
            self.log(f"READ -> Cache hit: '{self.data_cache[fh]}'")
        else:
            resp = self._rpc("READ", fh=fh)
            self._cache_attrs(fh, resp["mtime"])
            self.data_cache[fh] = resp["data"]
            self.log(f"READ -> Lấy từ server: '{resp['data']}'")
        return self.data_cache[fh]

    def write_file(self, fh, text):
        self.dirty[fh] = text
        self.log("WRITE -> Ghi vào bộ nhớ đệm, chưa gửi server.")

    def close_file(self, fh):
        # Close-to-open: khi close mới đẩy thay đổi về server
        if fh in self.dirty:
            mtime = self._rpc("WRITE", fh=fh, data=self.dirty[fh])["mtime"]
            self.data_cache.pop(fh, None)
            self._cache_attrs(fh, mtime)
            del self.dirty[fh]
            self.log(f"CLOSE -> WRITE FileHandle {fh}. Modified server file (mtime={mtime}).")
        else:
            self.log("CLOSE")


def run_client(client_id, pipe):
    # Nhận lệnh từ chương trình demo rồi gọi hàm tương ứng của client
    client = DFSClient(client_id)
    pipe.send("ready")
    while True:
        command, *args = pipe.recv()
        try:
            pipe.send(getattr(client, command)(*args))
        except DFSError as err:
            client.log(f"Lỗi: {err}")
            pipe.send(None)


# ==================== CHƯƠNG TRÌNH CHÍNH ====================
def start_process(target, *args):
    p = multiprocessing.Process(target=target, args=args, daemon=True)
    p.start()
    return p


def start_system():
    ready = multiprocessing.Event()
    procs = [start_process(run_server, ready)]
    if not ready.wait(timeout=15):
        sys.exit(f"Không khởi động được Server (kiểm tra cổng {PORT}).")
    pipes = {}
    for client_id in (1, 2, 3):
        pipes[client_id], child = multiprocessing.Pipe()
        procs.append(start_process(run_client, client_id, child))
    for client_id, pipe in pipes.items():
        if not pipe.poll(15):
            sys.exit(f"Không khởi động được Client {client_id}.")
        pipe.recv()

    def call(client_id, command, *args):
        pipes[client_id].send((command, *args))
        return pipes[client_id].recv()

    return procs, call


if __name__ == "__main__":
    print("=== LAB LECTURE 12: NFS / HDFS SIMULATOR ===")
    procs, call = start_system()

    print("\n--- 1. Client 1 mở và đọc file ---")
    fh = call(1, "lookup", "/docs/file.txt")
    call(1, "open_file", fh)
    call(1, "read_file", fh)
    call(1, "read_file", fh)

    print("\n--- 2. Client 2 sửa file ---")
    call(2, "lookup", "/docs/file.txt")
    call(2, "open_file", fh)
    call(2, "write_file", fh, "Client 2 da sua file.txt, version 2")
    call(2, "close_file", fh)

    print("\n--- 3. Client 3 mở sau khi Client 2 đóng: thấy ngay bản mới ---")
    call(3, "lookup", "/docs/file.txt")
    call(3, "open_file", fh)
    call(3, "read_file", fh)

    print("\n--- 4. Client 1 vẫn dùng bộ nhớ đệm cho tới khi hết TTL ---")
    call(1, "read_file", fh)
    time.sleep(ATTR_TTL)
    call(1, "read_file", fh)

    print("\n--- 5. DataNode_2 hỏng, Master tự nhân bản lại ---")
    shutil.rmtree(os.path.join(DATA_DIR, "DataNode_2"))
    time.sleep(HEARTBEAT * 3)
    call(2, "read_file", fh)
    for node in DATANODES:
        path = os.path.join(DATA_DIR, f"DataNode_{node}")
        print(f"[LAB] DataNode_{node}: {sorted(os.listdir(path)) if os.path.isdir(path) else 'đã hỏng'}")

    for p in procs:
        p.terminate()
