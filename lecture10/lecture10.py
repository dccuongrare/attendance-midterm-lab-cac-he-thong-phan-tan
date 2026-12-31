# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lab 1 (Lecture 10): Secure Group Multicast & ABAC
# Key Server và 8 client là các tiến trình riêng, giao tiếp qua TCP socket (cổng 7100)
# Cài đặt: pip install pycryptodome        Chạy: python lecture10.py
import json
import math
import multiprocessing
import os
import queue
import socket
import socketserver
import sys
import threading
import time
from datetime import time as clock_time

from Crypto.Cipher import AES

HOST, PORT = "127.0.0.1", 7100
NUM_MEMBERS = 8

# In log ra ngay để thứ tự log của các tiến trình không bị đảo
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)


# ==================== MÃ HÓA AES-256-GCM ====================
def seal(key, plaintext, aad):
    # aad (thông tin đi kèm) không được mã hóa nhưng được GCM bảo vệ, sửa aad thì giải mã sẽ lỗi
    cipher = AES.new(key, AES.MODE_GCM, nonce=os.urandom(12))
    cipher.update(aad.encode())
    ciphertext, tag = cipher.encrypt_and_digest(plaintext)
    return {"nonce": cipher.nonce.hex(), "ct": ciphertext.hex(), "tag": tag.hex()}


def unseal(key, box, aad):
    # Trả về None nếu sai khóa hoặc dữ liệu bị sửa
    try:
        cipher = AES.new(key, AES.MODE_GCM, nonce=bytes.fromhex(box["nonce"]))
        cipher.update(aad.encode())
        return cipher.decrypt_and_verify(bytes.fromhex(box["ct"]), bytes.fromhex(box["tag"]))
    except ValueError:
        return None


def block_aad(b):
    return f"REKEY|{b['node']}|{b['ver']}|{b['under']}|{b['under_ver']}"


def multicast_aad(msg):
    return f"MULTICAST|{msg['seq']}|{msg['sender']}|{msg['root_ver']}"


# ==================== CHÍNH SÁCH ABAC ====================
class ABACPolicyEngine:
    def evaluate(self, role, action, now):
        # ALLOW IF Client.Role == 'Publisher' AND Time >= 08:00 AND Time <= 18:00
        if action != "Multicast":
            reason = f"Action '{action}' không được hỗ trợ"
        elif role != "Publisher":
            reason = f"Role = {role}"
        elif not clock_time(8, 0) <= now <= clock_time(18, 0):
            reason = f"Time = {now:%H:%M}"
        else:
            print("[ABAC_ENGINE] Policy Evaluation PASSED -> Multicast Delivered.")
            return True
        print(f"[ABAC_ENGINE] Policy Evaluation FAILED ({reason}) -> Access Denied.")
        return False


# ==================== CÂY KHÓA LKH ====================
class LKHTree:
    # Cây nhị phân đầy đủ lưu dạng heap: gốc là nút 0, con của nút i là 2i+1 và 2i+2.
    # Nút lá giữ khóa riêng của thành viên, nút trong giữ KEK, nút gốc giữ khóa nhóm K_0.
    def __init__(self, num_members):
        self.height = math.ceil(math.log2(num_members))
        self.first_leaf = 2 ** self.height - 1
        self.keys = {n: os.urandom(32) for n in range(2 * self.first_leaf + 1)}
        self.vers = dict.fromkeys(self.keys, 0)
        self.leaf_of = {}       # member_id -> nút lá

    def _ancestors(self, node):
        # Các nút cha từ dưới lên tới gốc
        path = []
        while node:
            node = (node - 1) // 2
            path.append(node)
        return path

    def _renew(self, node):
        self.keys[node] = os.urandom(32)
        self.vers[node] += 1

    def _block(self, node, under, under_ver, under_key):
        # Khóa mới của nút `node` được mã hóa bằng khóa của nút `under`
        block = {"node": node, "ver": self.vers[node], "under": under, "under_ver": under_ver}
        block["box"] = seal(under_key, self.keys[node], block_aad(block))
        return block

    def join(self, member_id):
        # Khóa mới mã hóa bằng khóa cũ của chính nút đó: h block. Trả về None nếu nhóm đã đầy
        used = set(self.leaf_of.values())
        leaf = next((n for n in range(self.first_leaf, len(self.keys)) if n not in used), None)
        if leaf is None:
            return None
        self.leaf_of[member_id] = leaf
        self._renew(leaf)
        blocks = []
        for node in self._ancestors(leaf):
            old_ver, old_key = self.vers[node], self.keys[node]
            self._renew(node)
            blocks.append(self._block(node, node, old_ver, old_key))
        return blocks

    def leave(self, member_id):
        # Thay mọi khóa mà người rời nhóm biết. Khóa mới mã hóa bằng khóa của 2 nút con: d*h block.
        # Khóa lá cũng bị thay, nên block dành cho lá trống không ai mở được.
        leaf = self.leaf_of.pop(member_id)
        self._renew(leaf)
        blocks = []
        for node in self._ancestors(leaf):      # Từ dưới lên: khóa con luôn được đổi trước khóa cha
            self._renew(node)
            for child in (2 * node + 1, 2 * node + 2):
                blocks.append(self._block(node, child, self.vers[child], self.keys[child]))
        return blocks

    def member_keys(self, member_id):
        # Khóa lá + các KEK trên đường đi + khóa gốc = h + 1 khóa
        leaf = self.leaf_of[member_id]
        return {n: [self.vers[n], self.keys[n].hex()] for n in [leaf] + self._ancestors(leaf)}


# ==================== KEY SERVER (1 tiến trình) ====================
class KeyServer:
    def __init__(self, registry, sim_minutes):
        self.registry = registry        # member_id -> {"role", "secret"}, đăng ký từ trước
        self.sim_minutes = sim_minutes  # Đồng hồ mô phỏng của server (số phút tính từ 0 giờ)
        self.tree = LKHTree(NUM_MEMBERS)
        self.abac = ABACPolicyEngine()
        self.outboxes = set()           # Hàng đợi gửi của mọi kết nối
        self.last_req = {}              # member_id -> số thứ tự request gần nhất (chống gửi lại)
        self.seq = 0
        self.lock = threading.Lock()
        print(f"[KEY_SERVER] LKH Binary Tree Initialized (N={NUM_MEMBERS} Members, Height h={self.tree.height}).")

    def _broadcast(self, msg):
        # Kênh multicast là kênh mở: mọi kết nối đều nhận được bản mã, kể cả người ngoài nhóm
        for outbox in self.outboxes:
            outbox.put(msg)

    def join(self, req, nonce, outbox):
        member_id = req["id"]
        info = self.registry.get(member_id)
        # Client chứng minh danh tính bằng cách mã hóa nonce của server với khóa đăng ký trước
        if info is None or unseal(info["secret"], req["proof"], f"JOIN|{member_id}") != nonce:
            return {"type": "RESULT", "ok": False, "reason": "Xác thực thất bại"}
        if member_id in self.tree.leaf_of:
            return {"type": "RESULT", "ok": False, "reason": "Đã ở trong nhóm"}
        blocks = self.tree.join(member_id)
        if blocks is None:
            return {"type": "RESULT", "ok": False, "reason": "Nhóm đã đầy"}
        self.last_req[member_id] = 0
        print(f"[CLIENT_{member_id}] Joining Group... LKH Rekey Sent: {len(blocks)} Encrypted Blocks.")
        keys = json.dumps(self.tree.member_keys(member_id)).encode()
        outbox.put({"type": "KEYS", "box": seal(info["secret"], keys, f"KEYS|{member_id}|{nonce.hex()}")})
        self._broadcast({"type": "REKEY", "event": "JOIN", "blocks": blocks})
        return {"type": "RESULT", "ok": True}

    def leave(self, member_id):
        print(f"[CLIENT_{member_id}] Leaving Group... Executing Backward Secrecy Rekey.")
        blocks = self.tree.leave(member_id)
        print(f"[KEY_SERVER] Generated {len(blocks)} Rekey Blocks (d*h = 2*{self.tree.height}). Revoked Client_{member_id}.")
        self._broadcast({"type": "REKEY", "event": "LEAVE", "blocks": blocks})
        return {"type": "RESULT", "ok": True}

    def multicast(self, member_id, payload):
        minutes = self.sim_minutes.value
        now = clock_time(minutes // 60, minutes % 60)
        # Vai trò lấy từ danh sách đăng ký của server, không tin vai trò do client tự khai
        if not self.abac.evaluate(self.registry[member_id]["role"], "Multicast", now):
            return {"type": "RESULT", "ok": False, "reason": "Access Denied"}
        self.seq += 1
        msg = {"type": "MULTICAST", "seq": self.seq, "sender": member_id, "root_ver": self.tree.vers[0]}
        msg["box"] = seal(self.tree.keys[0], payload, multicast_aad(msg))
        print(f"[KEY_SERVER] Multicast Dispatch: AES-256 Payload Encrypted under Root Key K_0 (v{msg['root_ver']}).")
        self._broadcast(msg)
        return {"type": "RESULT", "ok": True}

    def member_request(self, member_id, req):
        # LEAVE và MULTICAST được mã hóa bằng khóa lá, nên server biết chắc ai gửi
        if member_id not in self.tree.leaf_of:
            return {"type": "RESULT", "ok": False, "reason": "Không phải thành viên"}
        payload = unseal(self.tree.keys[self.tree.leaf_of[member_id]], req["box"],
                         f"{req['type']}|{member_id}|{req['n']}")
        if payload is None or req["n"] <= self.last_req[member_id]:
            return {"type": "RESULT", "ok": False, "reason": "Request không hợp lệ"}
        self.last_req[member_id] = req["n"]
        return self.leave(member_id) if req["type"] == "LEAVE" else self.multicast(member_id, payload)

    def serve_connection(self, rfile, wfile):
        outbox, nonce, member_id = queue.Queue(), os.urandom(16), None

        def writer():       # Luồng gửi riêng, để một client chậm không làm nghẽn cả nhóm
            try:
                while (msg := outbox.get()) is not None:
                    wfile.write((json.dumps(msg) + "\n").encode())
            except OSError:
                pass

        threading.Thread(target=writer, daemon=True).start()
        with self.lock:
            outbox.put({"type": "HELLO", "nonce": nonce.hex()})
            self.outboxes.add(outbox)
        try:
            for line in rfile:
                req = json.loads(line)
                with self.lock:
                    if req["type"] == "JOIN" and member_id not in self.tree.leaf_of:
                        resp = self.join(req, nonce, outbox)
                        if resp["ok"]:
                            member_id = req["id"]
                    elif req["type"] in ("LEAVE", "MULTICAST"):
                        resp = self.member_request(member_id, req)
                    else:
                        resp = {"type": "RESULT", "ok": False, "reason": "Request không hợp lệ"}
                    outbox.put(resp)
        except (OSError, ValueError, KeyError, TypeError):
            pass            # Mất kết nối hoặc dữ liệu sai định dạng: đóng kết nối này
        finally:
            with self.lock:
                self.outboxes.discard(outbox)
                if member_id in self.tree.leaf_of:      # Client bị ngắt đột ngột cũng coi như rời nhóm
                    self.leave(member_id)
            outbox.put(None)


def run_key_server(registry, sim_minutes, ready):
    key_server = KeyServer(registry, sim_minutes)

    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            key_server.serve_connection(self.rfile, self.wfile)

    class Server(socketserver.ThreadingTCPServer):
        daemon_threads = True

    with Server((HOST, PORT), Handler) as server:
        ready.set()
        server.serve_forever()


# ==================== CLIENT (mỗi client là 1 tiến trình) ====================
class GroupClient:
    def __init__(self, member_id, secret):
        self.member_id, self.secret = member_id, secret
        self.keys = {}          # Mảng khóa đang giữ: node -> (version, khóa)
        self.leaf = None
        self.inbox = []         # Các tin đã giải mã được
        self.recorded = []      # Mọi gói tin bắt được trên kênh, dùng để thử tấn công
        self.key_history = set()    # Mọi khóa từng biết, kể cả khóa cũ
        self.req_no = 0
        self.lock = threading.Lock()
        self.results = queue.Queue()
        self.sock = socket.create_connection((HOST, PORT))
        self.rfile = self.sock.makefile("r", encoding="utf-8")
        self.nonce = bytes.fromhex(json.loads(self.rfile.readline())["nonce"])
        threading.Thread(target=self._listen, daemon=True).start()

    def _set_key(self, node, ver, key):
        self.keys[node] = (ver, key)
        self.key_history.add(key)

    def _listen(self):
        # Lắng nghe liên tục và cập nhật mảng khóa
        try:
            for line in self.rfile:
                msg = json.loads(line)
                with self.lock:
                    if msg["type"] == "RESULT":
                        self.results.put(msg)
                    elif msg["type"] == "KEYS":
                        aad = f"KEYS|{self.member_id}|{self.nonce.hex()}"
                        for node, (ver, key) in json.loads(unseal(self.secret, msg["box"], aad)).items():
                            self._set_key(int(node), ver, bytes.fromhex(key))
                        self.leaf, self.req_no = max(self.keys), 0
                    else:
                        self.recorded.append(msg)
                        if msg["type"] == "REKEY":
                            self._apply_rekey(msg)
                        elif msg["type"] == "MULTICAST" and 0 in self.keys:
                            text = unseal(self.keys[0][1], msg["box"], multicast_aad(msg))
                            if text is not None:
                                self.inbox.append(text.decode())
        except OSError:
            pass

    def _apply_rekey(self, msg):
        # Tìm block mã hóa bằng khóa mình đang giữ, giải mã để lấy KEK mới
        updated = []
        for b in msg["blocks"]:
            held = self.keys.get(b["under"])
            if held and held[0] == b["under_ver"]:
                key = unseal(held[1], b["box"], block_aad(b))
                if key:
                    self._set_key(b["node"], b["ver"], key)
                    updated.append(f"K_{b['node']}")
        if updated and msg["event"] == "LEAVE":
            print(f"[CLIENT_{self.member_id}] Received Rekey Msg -> Updated Path Keys ({', '.join(updated)}) "
                  f"to Root Key K_0 (v{self.keys[0][0]}).")

    def _call(self, req):
        self.sock.sendall((json.dumps(req) + "\n").encode())
        return self.results.get(timeout=10)

    def join(self):
        return self._call({"type": "JOIN", "id": self.member_id,
                           "proof": seal(self.secret, self.nonce, f"JOIN|{self.member_id}")})

    def _member_call(self, kind, payload=b""):
        with self.lock:
            if self.leaf is None:
                return {"ok": False, "reason": "Không phải thành viên"}
            self.req_no += 1
            req = {"type": kind, "n": self.req_no}
            req["box"] = seal(self.keys[self.leaf][1], payload, f"{kind}|{self.member_id}|{self.req_no}")
        return self._call(req)

    def multicast(self, text):
        return self._member_call("MULTICAST", text.encode())

    def leave(self):
        resp = self._member_call("LEAVE")
        if resp["ok"]:
            with self.lock:     # key_history vẫn còn, để thử dùng khóa cũ đọc tin mới
                self.keys, self.leaf = {}, None
        return resp

    def state(self):
        with self.lock:
            return {"root_ver": self.keys[0][0] if 0 in self.keys else None, "num_keys": len(self.keys),
                    "inbox": list(self.inbox), "recorded": len(self.recorded)}

    def attack(self):
        # Thử mọi khóa từng biết trên mọi gói tin đã bắt được. Khóa mới lấy được lại dùng để thử tiếp
        with self.lock:
            known, recorded = set(self.key_history), list(self.recorded)
        blocks = [b for m in recorded if m["type"] == "REKEY" for b in m["blocks"]]
        fresh = set(known)
        while fresh:
            found = {unseal(k, b["box"], block_aad(b)) for b in blocks for k in fresh} - {None}
            fresh = found - known
            known |= fresh
        return {m["seq"]: any(unseal(k, m["box"], multicast_aad(m)) is not None for k in known)
                for m in recorded if m["type"] == "MULTICAST"}


def run_client(member_id, secret, pipe):
    # Nhận lệnh từ chương trình demo rồi gọi hàm tương ứng của client
    client = GroupClient(member_id, secret)
    pipe.send("ready")
    while True:
        command, *args = pipe.recv()
        pipe.send(getattr(client, command)(*args))


# ==================== ĐIỀU KHIỂN DEMO ====================
class Lab:
    def __init__(self):
        ids = range(1, NUM_MEMBERS + 1)
        self.registry = {i: {"role": "Publisher" if i == 1 else "Subscriber", "secret": os.urandom(32)} for i in ids}
        self.sim_minutes = multiprocessing.Value("i", 10 * 60)      # Giả lập 10:00 sáng
        self.members = set()
        ready = multiprocessing.Event()
        self.server = multiprocessing.Process(target=run_key_server, args=(self.registry, self.sim_minutes, ready),
                                              daemon=True)
        self.server.start()
        if not ready.wait(timeout=15):
            sys.exit(f"Không khởi động được Key Server (kiểm tra cổng {PORT}).")
        self.pipes, self.procs = {}, {}
        for i in ids:
            self.pipes[i], child = multiprocessing.Pipe()
            self.procs[i] = multiprocessing.Process(target=run_client, args=(i, self.registry[i]["secret"], child),
                                                    daemon=True)
            self.procs[i].start()
        for i in ids:
            if not self.pipes[i].poll(15) or self.pipes[i].recv() != "ready":
                sys.exit(f"Không khởi động được Client {i}.")

    def call(self, member_id, command, *args):
        self.pipes[member_id].send((command, *args))
        return self.pipes[member_id].recv()

    def sync(self):
        # Chờ mọi client nhận xong các gói tin đang trên đường truyền
        deadline = time.time() + 10
        while time.time() < deadline:
            states = {i: self.call(i, "state") for i in self.pipes}
            if (len({states[i]["root_ver"] for i in self.members}) <= 1
                    and len({s["recorded"] for s in states.values()}) == 1):
                return states
            time.sleep(0.05)
        sys.exit("Các client không đồng bộ được khóa.")

    def join(self, member_id):
        resp = self.call(member_id, "join")
        if resp["ok"]:
            self.members.add(member_id)
        self.sync()
        return resp

    def leave(self, member_id):
        resp = self.call(member_id, "leave")
        if resp["ok"]:
            self.members.discard(member_id)
        self.sync()
        return resp

    def multicast(self, member_id, text):
        resp = self.call(member_id, "multicast", text)
        states = self.sync()
        if resp["ok"]:
            readers = [i for i, s in states.items() if s["inbox"] and s["inbox"][-1] == text]
            print(f"[LAB] '{text}': giải mã được ở Client {', '.join(map(str, readers))}.")
        return resp

    def stop(self):
        self.server.terminate()
        for p in self.procs.values():
            p.terminate()


def report_attack(member_id, seq, can_read):
    result = "ĐỌC ĐƯỢC (SAI!)" if can_read else "không giải mã được (ĐÚNG)"
    print(f"[LAB] Client {member_id} thử mọi khóa từng có với 'Tin {seq}': {result}.")


if __name__ == "__main__":
    print("=== LAB LECTURE 10: SECURE GROUP MULTICAST & ABAC ===")
    lab = Lab()
    try:
        print("\n--- 1. Lập nhóm, Client 3 chưa vào nhóm nhưng vẫn nghe lén kênh ---")
        for i in (1, 2, 4, 5, 6, 7, 8):
            lab.join(i)
        lab.multicast(1, "Tin 1")

        print("\n--- 2. Client 3 vào nhóm (Forward Secrecy: không đọc được tin cũ) ---")
        lab.join(3)
        print(f"[CLIENT_3] Đang giữ {lab.call(3, 'state')['num_keys']} khóa (khóa lá + KEK + khóa gốc).")
        report_attack(3, 1, lab.call(3, "attack")[1])
        lab.multicast(1, "Tin 2")

        print("\n--- 3. Client 7 rời nhóm (Backward Secrecy: không đọc được tin mới) ---")
        lab.leave(7)
        lab.multicast(1, "Tin 3")
        report_attack(7, 3, lab.call(7, "attack")[3])

        print("\n--- 4. ABAC từ chối khi sai vai trò hoặc ngoài giờ ---")
        lab.multicast(2, "Tin của Subscriber")
        lab.sim_minutes.value = 18 * 60 + 30
        lab.multicast(1, "Tin gửi lúc 18:30")
    finally:
        lab.stop()
    print("\n=== KẾT THÚC MÔ PHỎNG ===")
