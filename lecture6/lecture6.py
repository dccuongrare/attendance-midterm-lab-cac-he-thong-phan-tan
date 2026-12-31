# Tác giả: Đỗ Cao Cường - MSSV: N23DCCN007
# Môn học: Distributed Systems - Lecture 6 (Consistency & Replication)
# Phần chính (1 - 3): kho key-value theo quorum của Gifford (slide 37, 38)
# Phần bổ sung (4 - 6): Primary-Backup và Active Replication (slide 35, 36)
# Chạy: python lecture6.py
from itertools import combinations


class Replica:
    def __init__(self, name):
        self.name = name
        self.value = None
        self.version = 0

    def apply(self, value, version):
        self.value = value
        self.version = version


# --- PHẦN 1: KIỂM TRA HAI LUẬT QUORUM CỦA GIFFORD (slide 37, 38) ---
def check_rules(n, n_r, n_w):
    # Luật 1: N_r + N_w > N (đọc giao ghi); Luật 2: N_w > N/2 (ghi giao ghi)
    return n_r + n_w > n, n_w > n / 2


def count_stale_reads(n, n_r, n_w):
    # Duyệt mọi cách chọn quorum ghi và quorum đọc, đếm số lần đọc phải dữ liệu cũ
    stale = total = 0
    for write_quorum in combinations(range(n), n_w):
        replicas = [Replica(f"S{i + 1}") for i in range(n)]
        for r in replicas:
            r.apply("old", 1)
        for i in write_quorum:
            replicas[i].apply("new", 2)
        for read_quorum in combinations(replicas, n_r):
            newest = max(read_quorum, key=lambda r: r.version)
            total += 1
            stale += newest.value != "new"
    return stale, total


def count_write_conflicts(n, n_w):
    # Hai lần ghi không có server chung thì không biết tới nhau, có thể tạo ra 2 giá trị cùng version
    pairs = [(set(a), set(b)) for a in combinations(range(n), n_w) for b in combinations(range(n), n_w)]
    return sum(not a & b for a, b in pairs), len(pairs)


def analyze_quorum(label, n, n_r, n_w):
    rule1, rule2 = check_rules(n, n_r, n_w)
    stale, reads = count_stale_reads(n, n_r, n_w)
    conflicts, writes = count_write_conflicts(n, n_w)
    print(f"\n[{label}] N={n}, N_r={n_r}, N_w={n_w} => {'HỢP LỆ' if rule1 and rule2 else 'BỊ TỪ CHỐI'}")
    print(f"  Luật 1: {n_r}+{n_w} > {n}  -> {'Đạt' if rule1 else 'KHÔNG đạt'} | Đọc phải dữ liệu cũ: {stale}/{reads} trường hợp")
    print(f"  Luật 2: {n_w} > {n / 2}  -> {'Đạt' if rule2 else 'KHÔNG đạt'} | Hai lần ghi không giao nhau: {conflicts}/{writes} trường hợp")


# --- PHẦN 2 VÀ 3: KHO KEY-VALUE THEO QUORUM ---
class QuorumError(Exception):
    pass


class QuorumStore:
    # N server, mỗi server giữ {key: (version, value)}. Cấu hình vi phạm luật thì không tạo được kho
    def __init__(self, n, n_r, n_w):
        if not (1 <= n_r <= n and 1 <= n_w <= n):
            raise ValueError(f"N_r và N_w phải nằm trong khoảng 1 đến {n}")
        rule1, rule2 = check_rules(n, n_r, n_w)
        if not rule1:
            raise ValueError(f"vi phạm Luật 1: {n_r} + {n_w} không lớn hơn {n}")
        if not rule2:
            raise ValueError(f"vi phạm Luật 2: {n_w} không lớn hơn {n / 2}")
        self.n, self.n_r, self.n_w = n, n_r, n_w
        self.servers = {f"S{i + 1}": {} for i in range(n)}
        self.down = set()
        self.turn = 0           # Xoay vòng điểm bắt đầu để tải được chia đều
        self.contacted = 0      # Tổng số server đã phải liên hệ, dùng để so sánh chi phí

    def _pick(self, size, action):
        names = list(self.servers)
        order = names[self.turn % self.n:] + names[:self.turn % self.n]
        self.turn += 1
        alive = [s for s in order if s not in self.down]
        if len(alive) < size:
            raise QuorumError(f"{action} cần {size} server nhưng chỉ còn {len(alive)}")
        return alive[:size]

    def put(self, key, value):
        # Luật 2 đảm bảo quorum ghi luôn có server giữ version mới nhất, nên version mới luôn tăng
        quorum = self._pick(self.n_w, "Ghi")
        version = max(self.servers[s].get(key, (0, None))[0] for s in quorum) + 1
        for s in quorum:
            self.servers[s][key] = (version, value)
        self.contacted += self.n_w
        return version, quorum

    def get(self, key):
        # Luật 1 đảm bảo quorum đọc luôn có server giữ bản mới nhất: chọn version cao nhất
        quorum = self._pick(self.n_r, "Đọc")
        replies = {s: self.servers[s].get(key, (0, None)) for s in quorum}
        self.contacted += self.n_r
        return max(replies.values(), key=lambda r: r[0]), replies


def run_workload(n_r, n_w, reads, writes):
    # Trộn đều đọc và ghi, kiểm tra mọi lần đọc đều thấy giá trị vừa ghi. Trả về số server liên hệ
    store = QuorumStore(5, n_r, n_w)
    store.put("k", 0)
    store.contacted, latest, done = 0, 0, 0
    for i in range(1, reads + writes + 1):
        if i * writes // (reads + writes) > done:
            done += 1
            latest = i
            store.put("k", i)
        else:
            (_, value), _ = store.get("k")
            if value != latest:
                raise AssertionError("Đọc phải dữ liệu cũ")
    return store.contacted


def try_operation(store, kind, *args):
    try:
        if kind == "put":
            version, quorum = store.put(*args)
            print(f"  PUT {args[0]}={args[1]} -> THÀNH CÔNG, version {version} tại {', '.join(quorum)}")
        else:
            (version, value), replies = store.get(*args)
            detail = ", ".join(f"{s}:v{r[0]}" for s, r in replies.items())
            print(f"  GET {args[0]} -> THÀNH CÔNG, '{value}' (version {version}) từ [{detail}]")
    except QuorumError as err:
        print(f"  {kind.upper()} {args[0]} -> TỪ CHỐI: {err}")


def crash_test(label, n_r, n_w):
    print(f"\n[{label}] N_r={n_r}, N_w={n_w}")
    store = QuorumStore(5, n_r, n_w)
    try_operation(store, "put", "x", "A")
    for number, crashed in enumerate(("S1", "S2", "S3"), 1):
        store.down.add(crashed)
        print(f" {crashed} hỏng (còn {5 - number} server):")
        try_operation(store, "put", "x", f"B{number}")
        try_operation(store, "get", "x")


# --- PHẦN 4: PRIMARY-BACKUP KIỂU REMOTE-WRITE (slide 35) ---
class PrimaryBackup:
    def __init__(self, num_backups):
        self.primary = Replica("P")
        self.backups = [Replica(f"B{i + 1}") for i in range(num_backups)]

    def write(self, value):
        # Mọi lệnh ghi đi qua Primary, chỉ báo thành công khi tất cả Backup đã ACK
        version = self.primary.version + 1
        self.primary.apply(value, version)
        print(f"[P] Ghi '{value}' (Ver {version}), gửi cập nhật tới các Backup")
        acks = 0
        for backup in self.backups:
            backup.apply(value, version)
            acks += 1
            print(f"[{backup.name}] Đã cập nhật Ver {version} -> ACK")
        print(f"[P] Nhận đủ {acks}/{len(self.backups)} ACK -> báo ghi thành công cho client")

    def read_all(self):
        return {r.name: r.value for r in [self.primary] + self.backups}


# --- PHẦN 5: PRIMARY-BACKUP KIỂU LOCAL-WRITE (slide 35) ---
class LocalWritePrimary:
    # Vai trò Primary chuyển tới server cần ghi, sau đó server này ghi ngay tại chỗ
    def __init__(self, num_servers):
        self.servers = {f"S{i}": Replica(f"S{i}") for i in range(num_servers)}
        self.primary = "S0"
        self.offline = set()

    def write(self, name, value):
        if name != self.primary and not self._migrate(name):
            return False
        server = self.servers[name]
        server.apply(value, server.version + 1)
        print(f"[{name}] Ghi tại chỗ '{value}' (Ver {server.version})")
        self._propagate()
        return True

    def _migrate(self, name):
        # Server mới phải lấy trạng thái từ Primary cũ trước khi nhận vai trò
        if {name, self.primary} & self.offline:
            print(f"[{name}] Không liên lạc được với Primary {self.primary} -> từ chối ghi")
            return False
        old = self.servers[self.primary]
        self.servers[name].apply(old.value, old.version)
        print(f"[{name}] Lấy trạng thái Ver {old.version} từ {old.name} -> trở thành Primary mới")
        self.primary = name
        return True

    def _propagate(self):
        source = self.servers[self.primary]
        if source.name in self.offline:
            print(f"[{source.name}] Đang mất kết nối, sẽ gửi cập nhật sau")
            return
        updated = [s for s in self.servers.values() if s.name not in self.offline and s.version < source.version]
        for server in updated:
            server.apply(source.value, source.version)
        print(f"[{source.name}] Gửi Ver {source.version} tới {', '.join(s.name for s in updated) or 'không server nào'}")

    def disconnect(self, name):
        self.offline.add(name)
        print(f"[{name}] Mất kết nối mạng")

    def reconnect(self, name):
        self.offline.discard(name)
        print(f"[{name}] Kết nối lại")
        self._propagate()

    def read_all(self):
        return {s.name: s.value for s in self.servers.values()}


# --- PHẦN 6: ACTIVE REPLICATION / STATE MACHINE REPLICATION (slide 36) ---
class StateMachine:
    # Máy trạng thái xác định: cùng trạng thái đầu, cùng thứ tự lệnh thì cùng kết quả
    def __init__(self, name, total_order):
        self.name = name
        self.total_order = total_order
        self.x = 10
        self.next_seq = 1
        self.pending = {}   # Lệnh tới sớm, phải chờ lệnh có số thứ tự nhỏ hơn
        self.executed = []

    def deliver(self, seq, op, arg):
        if not self.total_order:
            self._execute(op, arg)
            return
        self.pending[seq] = (op, arg)
        while self.next_seq in self.pending:
            self._execute(*self.pending.pop(self.next_seq))
            self.next_seq += 1

    def _execute(self, op, arg):
        self.x = self.x + arg if op == "Add" else self.x * arg
        self.executed.append(f"{op}({arg})")


def active_replication(total_order):
    # Mỗi lệnh được gửi thẳng tới mọi bản sao. Sequencer gắn số thứ tự toàn cục 1, 2, 3
    operations = {1: ("Add", 5), 2: ("Mul", 2), 3: ("Add", 1)}
    arrival = {"R1": [1, 2, 3], "R2": [2, 1, 3], "R3": [3, 2, 1]}     # Mạng làm đảo thứ tự tới nơi
    replicas = [StateMachine(name, total_order) for name in arrival]
    for replica in replicas:
        for seq in arrival[replica.name]:
            replica.deliver(seq, *operations[seq])
        print(f"[{replica.name}] Nhận theo thứ tự {arrival[replica.name]}, "
              f"thực hiện {' -> '.join(replica.executed)} => x = {replica.x}")
    same = len({r.x for r in replicas}) == 1
    print(f"  Các bản sao {'GIỐNG NHAU' if same else 'KHÁC NHAU'}")
    return same


if __name__ == "__main__":
    print("=== PHẦN 1: KIỂM TRA HAI LUẬT QUORUM (N = 5) ===")
    analyze_quorum("Ưu tiên đọc (read-heavy)", 5, 1, 5)
    analyze_quorum("Cân bằng, cũng là N_w nhỏ nhất hợp lệ (write-heavy)", 5, 3, 3)
    analyze_quorum("Ghi nhanh quá mức", 5, 5, 1)
    analyze_quorum("Cả hai đều nhỏ", 5, 2, 2)
    print("\nThử tạo kho key-value với các cấu hình trên:")
    for config in ((1, 5), (3, 3), (5, 1), (2, 2)):
        try:
            QuorumStore(5, *config)
            print(f"  N_r={config[0]}, N_w={config[1]} -> tạo được")
        except ValueError as err:
            print(f"  N_r={config[0]}, N_w={config[1]} -> từ chối, {err}")

    print("\n=== PHẦN 2: CHI PHÍ VỚI TẢI ĐỌC NHIỀU VÀ GHI NHIỀU ===")
    print("Tổng số server phải liên hệ cho 100 thao tác (càng ít càng tốt):")
    print("  Cấu hình        | 90 đọc + 10 ghi | 10 đọc + 90 ghi")
    for config in ((1, 5), (2, 4), (3, 3)):
        read_heavy, write_heavy = run_workload(*config, 90, 10), run_workload(*config, 10, 90)
        print(f"  N_r={config[0]}, N_w={config[1]}    | {read_heavy:>15} | {write_heavy:>15}")
    print("Mọi lần đọc đều trả về giá trị mới nhất.")

    print("\n=== PHẦN 3: KHẢ NĂNG CHỊU LỖI KHI SERVER HỎNG DẦN ===")
    crash_test("Ưu tiên đọc", 1, 5)
    crash_test("Cân bằng", 3, 3)

    print("\n=== PHẦN 4: PRIMARY-BACKUP (REMOTE-WRITE) ===")
    system = PrimaryBackup(num_backups=3)
    system.write("x=1")
    system.write("x=2")
    print(f"[CLIENT] Đọc từ mọi bản sao: {system.read_all()}")

    print("\n=== PHẦN 5: PRIMARY-BACKUP (LOCAL-WRITE) ===")
    system = LocalWritePrimary(num_servers=3)
    system.write("S0", "x=1")
    system.write("S1", "x=2")       # S1 cần ghi nên nhận vai trò Primary
    system.disconnect("S1")
    system.write("S1", "x=3")       # Primary vẫn ghi được khi mất mạng
    system.write("S2", "x=4")       # Server khác không giành được vai trò, tránh có 2 Primary
    system.reconnect("S1")
    print(f"[CLIENT] Đọc từ mọi bản sao: {system.read_all()}")

    print("\n=== PHẦN 6: ACTIVE REPLICATION (x ban đầu = 10) ===")
    print("Không có thứ tự toàn cục:")
    active_replication(total_order=False)
    print("Có totally-ordered multicast:")
    active_replication(total_order=True)
