# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Lecture 5: Two-Phase Commit (2PC) với Write-Ahead Log và phục hồi sau sự cố
# 1 Coordinator và 3 Participant đều là socket server, mỗi bên có file WAL riêng
import os
import socket
import threading
import time

COORD_PORT = 6000
PARTICIPANT_PORTS = {1: 6001, 2: 6002, 3: 6003}
LOG_DIR = os.path.dirname(os.path.abspath(__file__))    # File WAL nằm cạnh file chương trình


def send(port, message, timeout=2.0):
    # Gửi 1 thông điệp và chờ trả lời. Trả về None nếu bên nhận không phản hồi
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=timeout) as sock:
            sock.sendall(message.encode('utf-8'))
            return sock.recv(1024).decode('utf-8') or None
    except OSError:
        return None


class WALogger:
    def __init__(self, filename, fresh):
        self.path = os.path.join(LOG_DIR, filename)
        self.lock = threading.Lock()
        if fresh and os.path.exists(self.path):
            os.remove(self.path)    # Bắt đầu mô phỏng mới. Khi phục hồi (fresh=False) thì giữ nguyên log

    def write(self, state, tx_id):
        with self.lock, open(self.path, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {state} {tx_id}\n")
            f.flush()
            os.fsync(f.fileno())    # Đảm bảo ghi thẳng xuống đĩa ổn định

    def replay(self):
        # Đọc lại log, trả về {tx_id: [các trạng thái theo thứ tự]}
        history = {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    if line.endswith("\n"):     # Bỏ dòng cuối nếu đang ghi dở thì bị sập
                        state, tx_id = line.split("] ", 1)[1].split()
                        history.setdefault(int(tx_id), []).append(state)
        return history


class SocketServer:
    # Phần chung: lắng nghe ở 1 cổng và trả lời từng thông điệp
    def __init__(self, port):
        self.is_alive = True
        self.sock = socket.create_server(('127.0.0.1', port))

    def start(self):
        self.thread = threading.Thread(target=self._accept_loop, daemon=True)
        self.thread.start()

    def _accept_loop(self):
        while self.is_alive:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                break
            try:
                with conn:
                    data = conn.recv(1024).decode('utf-8')
                    if data and self.is_alive:
                        conn.sendall(self.process_message(data).encode('utf-8'))
            except OSError:
                pass
            self.after_message()

    def after_message(self):
        pass

    def stop(self):
        self.is_alive = False
        self.sock.close()


class Participant(SocketServer):
    def __init__(self, pid, vote_behavior="COMMIT", fresh=True):
        super().__init__(PARTICIPANT_PORTS[pid])
        self.pid = pid
        self.vote_behavior = vote_behavior  # "COMMIT" hoặc "ABORT" (giả lập xung đột khóa)
        self.crash_after_vote = False       # Tiêm lỗi: sập ngay sau khi trả lời phiếu
        self.logger = WALogger(f"wal_participant_{pid}.log", fresh)
        self.states = {tx: h[-1] for tx, h in self.logger.replay().items()}

    def _log_state(self, state, tx_id):
        self.logger.write(state, tx_id)     # Ghi log trước, đổi trạng thái sau
        self.states[tx_id] = state

    def process_message(self, message):
        kind, tx_id = message.split()
        tx_id = int(tx_id)
        if kind == "VOTE_REQUEST":
            if self.vote_behavior == "COMMIT":
                vote, note = "VOTE_COMMIT", ""
            else:
                vote, note = "VOTE_ABORT", "Lock Conflict! -> "
            self._log_state(vote, tx_id)
            print(f"[P{self.pid}] {note}Log {vote} -> Reply {vote}")
            return vote
        if kind in ("GLOBAL_COMMIT", "GLOBAL_ABORT"):
            self.apply_decision(kind, tx_id, "Recv")
            return "ACK"
        return "NACK"

    def apply_decision(self, decision, tx_id, source):
        if self.states.get(tx_id) == decision:
            return      # Coordinator gửi lại quyết định đã thực hiện, chỉ cần ACK
        self._log_state(decision, tx_id)
        action = "Commit" if decision == "GLOBAL_COMMIT" else "Rollback"
        print(f"[P{self.pid}] {source} {decision} Tx {tx_id} -> {action} -> Reply ACK")

    def after_message(self):
        if self.crash_after_vote and "VOTE_COMMIT" in self.states.values():
            print(f"[P{self.pid}] *** SẬP sau khi bỏ phiếu ***")
            self.stop()

    def recover(self):
        # Phục hồi từ WAL: tìm các giao dịch chưa có quyết định cuối
        print(f"[P{self.pid}] Khởi động lại, đọc WAL: "
              + ", ".join(f"Tx {tx} = {state}" for tx, state in self.states.items()))
        for tx_id, state in list(self.states.items()):
            if state == "VOTE_ABORT":       # Đã bỏ phiếu hủy thì chắc chắn giao dịch bị hủy
                self.apply_decision("GLOBAL_ABORT", tx_id, "Tự suy ra")
                send(COORD_PORT, f"ACK_P{self.pid} {tx_id}")
            elif state == "VOTE_COMMIT":    # Đã hứa commit thì không được tự quyết, phải hỏi Coordinator
                print(f"[P{self.pid}] Tx {tx_id} chưa rõ kết quả -> Hỏi Coordinator")
                decision = None
                while decision not in ("GLOBAL_COMMIT", "GLOBAL_ABORT"):
                    decision = send(COORD_PORT, f"DECISION_REQUEST {tx_id}")
                    if decision not in ("GLOBAL_COMMIT", "GLOBAL_ABORT"):
                        time.sleep(0.5)     # Coordinator chưa sống lại hoặc chưa quyết định
                self.apply_decision(decision, tx_id, "Nhận")
                send(COORD_PORT, f"ACK_P{self.pid} {tx_id}")


class Coordinator(SocketServer):
    def __init__(self, fresh=True):
        super().__init__(COORD_PORT)
        self.logger = WALogger("wal_coordinator.log", fresh)
        self.history = self.logger.replay()
        self.acks = {}
        self.lock = threading.Lock()

    def _log_state(self, state, tx_id):
        self.logger.write(state, tx_id)
        self.history.setdefault(tx_id, []).append(state)

    def _decision(self, tx_id):
        return next((s for s in self.history.get(tx_id, []) if s.startswith("GLOBAL_")), None)

    def process_message(self, message):
        kind, tx_id = message.split()
        tx_id = int(tx_id)
        if kind == "DECISION_REQUEST":
            return self._decision(tx_id) or "UNDECIDED"
        if kind.startswith("ACK_P"):
            self._add_ack(tx_id, int(kind[5:]))
            return "OK"
        return "NACK"

    def execute_transaction(self, tx_id, crash_before_broadcast=False):
        print(f"[COORD] Tx {tx_id} Started -> Log START_2PC")
        self._log_state("START_2PC", tx_id)

        # Pha 1: xin phiếu của tất cả participants
        print("[COORD] Multicast VOTE_REQUEST")
        votes = {}
        for pid, port in PARTICIPANT_PORTS.items():
            votes[pid] = send(port, f"VOTE_REQUEST {tx_id}") or "TIMEOUT"
        summary = ", ".join(f"P{p}={v}" for p, v in votes.items())

        # Pha 2: ghi quyết định vào WAL trước, sau đó mới gửi đi
        decision = "GLOBAL_COMMIT" if all(v == "VOTE_COMMIT" for v in votes.values()) else "GLOBAL_ABORT"
        self._log_state(decision, tx_id)
        print(f"[COORD] Recv {summary} -> Log {decision}")
        if crash_before_broadcast:
            print("[COORD] *** SẬP trước khi gửi quyết định ***")
            self.stop()
            return
        self.broadcast_decision(tx_id)

    def broadcast_decision(self, tx_id):
        decision = self._decision(tx_id)
        print(f"[COORD] Multicast {decision}")
        for pid, port in PARTICIPANT_PORTS.items():
            if send(port, f"{decision} {tx_id}") == "ACK":
                self._add_ack(tx_id, pid)
            else:
                print(f"[COORD] P{pid} không phản hồi, chờ P{pid} phục hồi")

    def _add_ack(self, tx_id, pid):
        with self.lock:
            acks = self.acks.setdefault(tx_id, set())
            acks.add(pid)
            if len(acks) == len(PARTICIPANT_PORTS) and "END_2PC" not in self.history[tx_id]:
                self._log_state("END_2PC", tx_id)
                result = "Committed" if self._decision(tx_id) == "GLOBAL_COMMIT" else "Aborted"
                print(f"[SYSTEM] Tx {tx_id} {result} Cleanly.")

    def recover(self):
        # Phục hồi từ WAL: hoàn tất các giao dịch chưa có END_2PC
        print("[COORD] Khởi động lại, đọc WAL: "
              + ", ".join(f"Tx {tx} = {h[-1]}" for tx, h in self.history.items()))
        for tx_id, states in list(self.history.items()):
            if "END_2PC" in states:
                continue
            if self._decision(tx_id) is None:   # Sập khi chưa quyết định thì hủy cho an toàn
                print(f"[COORD] Tx {tx_id} chưa có quyết định -> Log GLOBAL_ABORT")
                self._log_state("GLOBAL_ABORT", tx_id)
            self.broadcast_decision(tx_id)


if __name__ == "__main__":
    participants = {pid: Participant(pid) for pid in PARTICIPANT_PORTS}
    coord = Coordinator()
    for server in [*participants.values(), coord]:
        server.start()

    print("--- Tx 101: P3 bỏ phiếu ABORT ---")
    participants[3].vote_behavior = "ABORT"
    coord.execute_transaction(101)
    participants[3].vote_behavior = "COMMIT"

    print("\n--- Tx 102: P2 sập sau khi bỏ phiếu, rồi phục hồi từ log ---")
    participants[2].crash_after_vote = True
    coord.execute_transaction(102)
    participants[2] = Participant(2, fresh=False)
    participants[2].start()
    participants[2].recover()

    print("\n--- Tx 103: Coordinator sập sau khi ghi quyết định, rồi phục hồi từ log ---")
    coord.execute_transaction(103, crash_before_broadcast=True)
    # Giới hạn của 2PC: đã bỏ phiếu COMMIT thì phải chờ, không được tự commit hay abort
    blocked = [f"P{pid}" for pid, p in participants.items() if p.states[103] == "VOTE_COMMIT"]
    print(f"[SYSTEM] {', '.join(blocked)} đang BỊ CHẶN ở VOTE_COMMIT, phải chờ Coordinator phục hồi")
    coord = Coordinator(fresh=False)
    coord.start()
    coord.recover()

    for server in [*participants.values(), coord]:
        server.stop()
