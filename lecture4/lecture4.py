# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lecture 4 (Leader Election, thuật toán Bully)
import random
import socket
import sys
import threading
import time

# Cấu hình 5 tiến trình với các cổng tương ứng (P1 -> P5)
PORTS = {1: 5001, 2: 5002, 3: 5003, 4: 5004, 5: 5005}

def log(text):
    # Ghi cả dòng trong 1 lần để log của các luồng không bị dính vào nhau
    sys.stdout.write(text + "\n")
    sys.stdout.flush()

def names(pids):
    return ", ".join(f"P{p}" for p in pids)

class ProcessNode(threading.Thread):
    def __init__(self, pid):
        super().__init__()
        self.pid = pid
        self.port = PORTS[pid]
        self.leader = 5  # Mặc định ban đầu P5 là leader
        self.coordinator_event = threading.Event() # Báo hiệu đã nhận COORDINATOR
        self.is_alive = True
        self.election_in_progress = False
        self.lock = threading.Lock()
        
        # Socket lắng nghe kết nối từ các tiến trình khác
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind(('127.0.0.1', self.port))
        self.server_sock.listen(5)

    def run(self):
        # Luồng lắng nghe thông điệp đến
        threading.Thread(target=self._listen_loop, daemon=True).start()
        
        # Luồng giám sát Leader (Heartbeat giả lập để phát hiện Leader chết)
        if self.pid != 5:
            threading.Thread(target=self._monitor_leader, daemon=True).start()

        while self.is_alive:
            time.sleep(1)

    def _listen_loop(self):
        while self.is_alive:
            try:
                self.server_sock.settimeout(1.0)
                conn, _ = self.server_sock.accept()
                data = conn.recv(1024).decode('utf-8')
                if data:
                    self._handle_message(data, conn)
                conn.close()
            except socket.timeout:
                continue
            except Exception:
                break

    def _handle_message(self, message, conn):
        if not self.is_alive:
            return
        parts = message.split(':')
        m_type = parts[0]
        sender_id = int(parts[1])

        with self.lock:
            if m_type == "ELECTION":
                conn.sendall("OK".encode('utf-8'))
                log(f"[P{self.pid}] Recv ELECTION from P{sender_id} -> Reply OK")
                if not self.election_in_progress:
                    threading.Thread(target=self.start_election, daemon=True).start()

            elif m_type == "COORDINATOR":
                self.leader = sender_id
                self.election_in_progress = False
                self.coordinator_event.set()
                log(f"[P{self.pid}] Recv COORDINATOR from P{sender_id} -> Cập nhật Leader mới: P{self.leader}")
            
            elif m_type == "PING":
                conn.sendall("ALIVE".encode('utf-8'))

    def _monitor_leader(self):
        # Kiểm tra xem leader hiện tại có còn sống không sau mỗi vài giây
        while self.is_alive:
            time.sleep(random.uniform(2, 4)) # Mỗi tiến trình kiểm tra ở thời điểm khác nhau
            leader = self.leader
            if self.is_alive and leader and leader != self.pid:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(1.5)
                    sock.connect(('127.0.0.1', PORTS[leader]))
                    sock.sendall(f"PING:{self.pid}".encode('utf-8'))
                    resp = sock.recv(1024).decode('utf-8')
                    sock.close()
                    if resp != "ALIVE":
                        raise Exception()
                except Exception:
                    with self.lock:
                        # Bỏ qua nếu trong lúc chờ đã có leader mới hoặc đang bầu cử
                        if self.leader != leader or self.election_in_progress:
                            continue
                        self.leader = None
                    log(f"[P{self.pid}] Timeout phát hiện Leader P{leader} đã chết! Khởi động Bầu cử...")
                    self.start_election()

    def start_election(self):
        with self.lock:
            if self.election_in_progress:
                return
            self.election_in_progress = True
            self.coordinator_event.clear()

        # Gửi ELECTION tới tất cả các tiến trình có ID cao hơn
        higher = [p for p in PORTS if p > self.pid]
        if higher:
            log(f"[P{self.pid}] Send ELECTION -> {names(higher)}")
        replies = []
        senders = [threading.Thread(target=self._send_election, args=(p, replies)) for p in higher]
        for t in senders:
            t.start()
        for t in senders:
            t.join()

        if replies:
            # Có node cao hơn còn sống -> nhường và chờ COORDINATOR
            log(f"[P{self.pid}] Recv OK from {names(sorted(replies))} -> Chờ COORDINATOR")
            announced = self.coordinator_event.wait(timeout=5)
            with self.lock:
                self.election_in_progress = False
            if not announced and self.is_alive:
                log(f"[P{self.pid}] Không nhận được COORDINATOR -> Bầu cử lại")
                self.start_election()
        elif self.is_alive:
            # Không có node cao hơn phản hồi -> Tự nhận làm Leader và quảng bá
            with self.lock:
                self.leader = self.pid
                self.election_in_progress = False
            log(f"[P{self.pid}] Timeout waiting for {names(higher) or 'nobody'} -> NEW LEADER!")
            self.broadcast_coordinator()

    def _send_election(self, p_id, replies):
        try:
            with socket.create_connection(('127.0.0.1', PORTS[p_id]), timeout=1.0) as sock:
                sock.sendall(f"ELECTION:{self.pid}".encode('utf-8'))
                if sock.recv(1024).decode('utf-8') == "OK":
                    replies.append(p_id)
        except Exception:
            pass # Node cao hơn đã chết

    def broadcast_coordinator(self):
        # Theo thuật toán Bully, chỉ cần thông báo cho các tiến trình có ID thấp hơn
        lower = [p for p in PORTS if p < self.pid]
        log(f"[P{self.pid}] Broadcast COORDINATOR victory to {names(lower)}")
        for p_id in lower:
            try:
                with socket.create_connection(('127.0.0.1', PORTS[p_id]), timeout=1.0) as sock:
                    sock.sendall(f"COORDINATOR:{self.pid}".encode('utf-8'))
            except Exception:
                pass

    def stop(self):
        self.is_alive = False
        try:
            self.server_sock.close()
        except:
            pass

if __name__ == "__main__":
    nodes = {}
    for i in range(1, 6):
        node = ProcessNode(i)
        nodes[i] = node
        node.start()
    
    print("[SYSTEM] Khởi chạy hệ thống. P5 đang là Leader mặc định.")
    time.sleep(2)

    print("\n--- [TEST TIÊM LỖI] Hủy diệt Active Leader P5 ---")
    nodes[5].stop()  # Tắt P5
    print("[SYSTEM] Active Leader P5 terminated.")

    # Chờ cơ chế timeout phát hiện và bầu cử lại
    time.sleep(9)

    print()
    for i in range(1, 5):
        print(f"Trạng thái Leader hiện tại của P{i}: P{nodes[i].leader}")

    # Dọn dẹp hệ thống
    for node in nodes.values():
        node.stop()
