# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lecture 3 (Lamport Clock & Vector Clock)
# 3 luồng P0, P1, P2 chỉ trao đổi thông tin qua hàng đợi, không đọc đồng hồ của nhau
import threading
import time
import random
import queue

NUM_PROCESSES = 3

class ProcessNode(threading.Thread):
    def __init__(self, pid, message_queues, all_sent):
        super().__init__()
        self.pid = pid
        self.queues = message_queues
        self.in_queue = message_queues[pid]
        self.all_sent = all_sent    # Rào chắn: chờ cả 3 luồng gửi xong
        
        # Bộ đếm Lamport scalar
        self.lamport_clock = 0
        self.lock = threading.Lock()
        
        # Vector Clock khởi tạo mảng 3 phần tử bằng 0
        self.vector_clock = [0] * NUM_PROCESSES
        self.is_running = True

    def run(self):
        # Vòng lặp mô phỏng sự kiện ngẫu nhiên của tiến trình
        steps = 0
        while self.is_running and steps < 5:
            time.sleep(random.uniform(0.5, 1.5))
            
            # Xử lý các tin nhắn đến nếu có trong hàng đợi
            self.drain_queue()

            # Quyết định hành động ngẫu nhiên: Sự kiện nội bộ hoặc Gửi tin nhắn
            action = random.choice(["LOCAL", "SEND"])
            if action == "LOCAL":
                with self.lock:
                    self.lamport_clock += 1
                    self.vector_clock[self.pid] += 1
                    print(f"[P{self.pid}] LOCAL EVENT | Lamport: {self.lamport_clock} | Vector: {self.vector_clock}")
            elif action == "SEND":
                target_pid = random.choice([p for p in range(NUM_PROCESSES) if p != self.pid])
                with self.lock:
                    self.lamport_clock += 1
                    self.vector_clock[self.pid] += 1
                    l_val = self.lamport_clock
                    v_val = list(self.vector_clock)
                
                # Ghi log trước khi gửi, để dòng SEND luôn nằm trước dòng RECV tương ứng
                print(f"[P{self.pid}] SEND MSG to P{target_pid} | Lamport: {l_val} | Vector: {v_val}")
                self.queues[target_pid].put(("MSG", self.pid, l_val, v_val))
            
            steps += 1

        # Khi không còn ai gửi nữa thì nhận nốt các tin còn trong hàng đợi, để không tin nào bị bỏ sót
        self.all_sent.wait()
        self.drain_queue()

    def drain_queue(self):
        while not self.in_queue.empty():
            msg_type, src_pid, l_time, v_time = self.in_queue.get()
            self.handle_message(src_pid, l_time, v_time)

    def handle_message(self, src_pid, incoming_lamport, incoming_vector):
        with self.lock:
            # Cập nhật Lamport Clock theo quy tắc max + 1
            self.lamport_clock = max(self.lamport_clock, incoming_lamport) + 1
            
            # Kiểm tra xung đột vector trước khi merge (Phát hiện Concurrency Conflict ||)
            before_merge = list(self.vector_clock)
            is_concurrent = self.check_concurrency(before_merge, incoming_vector)
            
            # Cập nhật Vector Clock theo quy tắc max từng thành phần
            for i in range(NUM_PROCESSES):
                self.vector_clock[i] = max(self.vector_clock[i], incoming_vector[i])
            self.vector_clock[self.pid] += 1
            
            print(f"[P{self.pid}] RECV MSG fr P{src_pid} | Lamport: {self.lamport_clock} | Vector: {self.vector_clock}")
            if is_concurrent:
                print(f"⚠️ [P{self.pid}] PHÁT HIỆN XUNG ĐỘT (CONCURRENT CONFLICT) với P{src_pid}! Trước khi gộp: {before_merge} || Nhận: {incoming_vector}")

    def check_concurrency(self, v1, v2):
        # Trả về True nếu v1 và v2 độc lập / xung đột đồng thời (v1 || v2)
        v1_le_v2 = all(v1[i] <= v2[i] for i in range(NUM_PROCESSES))
        v2_le_v1 = all(v2[i] <= v1[i] for i in range(NUM_PROCESSES))
        return not v1_le_v2 and not v2_le_v1

    def stop(self):
        self.is_running = False

if __name__ == "__main__":
    # Khởi tạo các hàng đợi thông điệp an toàn cho 3 tiến trình
    queues = {i: queue.Queue() for i in range(NUM_PROCESSES)}
    all_sent = threading.Barrier(NUM_PROCESSES)
    nodes = [ProcessNode(i, queues, all_sent) for i in range(NUM_PROCESSES)]

    print("[SYSTEM] Khởi chạy Mô phỏng Đồng hồ Lô-gic (Lamport & Vector Clocks)...")
    for node in nodes:
        node.start()

    # Chờ các tiến trình chạy xong mô phỏng
    for node in nodes:
        node.join()

    print("[SYSTEM] Mô phỏng hoàn tất.")
