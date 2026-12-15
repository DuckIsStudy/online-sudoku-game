# Online Multiplayer Sudoku Game (Desktop Client–Server)

  
> **Tên đề tài:** Trò chơi Sudoku Trực tuyến Hai Người Chơi (Online Multiplayer Sudoku Game)  
> **Môn học:** Đồ án Lập trình Mạng  
> **Hình thức ứng dụng:** Desktop Application giao tiếp qua **TCP Socket**  
> **Link Video Demo:** `[Cập nhật link YouTube (Public / Unlisted) sau khi quay demo]`

---

## 1. Danh sách thành viên & Phân công

### Thành viên nhóm

| STT | Họ và tên | GitHub Username | Email GitHub | Vai trò |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Lê Ngô Hữu Đức *(Leader)* | `@DuckIsStudy` | `lengohuuducb2.c3hn2020@gmail.com` | Trưởng nhóm, Kiến trúc mạng & TCP Server |
| 2 | Nguyễn Tuấn Anh | `@canhchimdoncoi` | `anhnt5677@ut.edu.vn` | Backend: Xử lý kết nối, Validation & Logging |
| 3 | Võ Phan Quang Lực | `@windy468` | `voluc34@gmail.com` | Backend: Logic Sudoku, Quản lý phòng & CSDL |
| 4 | Hoàng Gia Long | `@gialong611` | `hoanggialong2006lk@gmail.com` | Client: TCP Client, Luồng nền & Cửa sổ chính |
| 5 | Ngô Thị Phương Thúy | `@ngothiphuongthuy` | `phuongthuyngo208207@gmail.com` | Client GUI (Tkinter) & Báo cáo (`DOCX`) |
| 6 | Quách Vĩnh Tiến | `@tiencm0105` | `tiencm0105@gmail.com` | Kiểm thử (Functional/Stress), Slide (`PPTX`) & Demo |

### Phân công công việc chi tiết

1. **Lê Ngô Hữu Đức (Leader) — `@DuckIsStudy`**
   - Thiết kế kiến trúc Client–Server và giao thức bản tin dùng chung (`Code/Shared/protocol.py`, `constants.py`).
   - Xây dựng TCP Server đa luồng, vòng lặp lắng nghe kết nối và cấu hình mạng (`Code/Server/main.py`, `server.py`, `config.py`).
   - Quản lý tiến độ GitHub hàng tuần, kiểm tra quy tắc commit/branch và điều phối tích hợp toàn hệ thống.

2. **Nguyễn Tuấn Anh — `@canhchimdoncoi`**
   - Xây dựng luồng xử lý từng Client (`Code/Server/client_handler.py`): kiểm tra tính hợp lệ của dữ liệu nhận từ Client, xử lý timeout và ngắt kết nối đột ngột (đảm bảo 1 Client lỗi không làm sập Server hay Client khác).
   - Xây dựng cơ chế ghi log sự kiện quan trọng phía Server (`Code/Server/logger.py`) và đảm bảo giải phóng socket/tài nguyên khi kết thúc hoặc gặp lỗi.

3. **Võ Phan Quang Lực — `@windy468`**
   - Xây dựng thuật toán sinh đề Sudoku 9×9, lưu giữ đáp án phía Server và kiểm tra nước đi hợp lệ (`Code/Server/sudoku_logic.py`).
   - Quản lý vòng đời phòng chơi, ghép 2 người chơi, đồng hồ đếm ngược đồng bộ và phân định thắng/thua/hòa (`Code/Server/room_manager.py`).
   - Thiết kế lược đồ và kết nối cơ sở dữ liệu (`Code/Server/database.py`, `Extra/db_scripts/init_db.sql`).

4. **Hoàng Gia Long — `@gialong611`**
   - Xây dựng TCP Client chạy trên luồng nền có timeout và tự động báo lỗi mất kết nối, giúp giao diện không bị treo (`Code/Client/network_client.py`, `config.py`, `main.py`).
   - Xây dựng cửa sổ ứng dụng chính (`Code/Client/ui/app_window.py`) hiển thị rõ trạng thái mạng (đang kết nối, đang xử lý, thành công, thất bại) và điều hướng giữa các màn hình.

5. **Ngô Thị Phương Thúy — `@ngothiphuongthuy`**
   - Thiết kế và hiện thực các màn hình giao diện Tkinter: Trang chủ, Sảnh tạo/vào phòng, Bảng Sudoku 9×9 + tiến độ đối thủ, Màn hình kết quả (`home_frame.py`, `lobby_frame.py`, `game_frame.py`, `result_frame.py`).
   - Vẽ sơ đồ kiến trúc/giao thức (`DOCX/diagrams/`) và biên soạn báo cáo đồ án (`DOCX/`).

6. **Quách Vĩnh Tiến — `@tiencm0105`**
   - Viết và thực thi kịch bản Functional Test, kiểm thử dữ liệu không hợp lệ và kịch bản mất kết nối đột ngột (`test_functional.py`, `test_invalid_and_disconnect.py`).
   - Thực hiện Stress Test & Performance Test với tối thiểu 2 mức tải khác nhau (`test_stress.py`), lưu log và ảnh chụp bằng chứng (`Extra/test_logs/`, `DOCX/test_evidence/`).
   - Thiết kế slide thuyết trình (`PPTX/`) và quay/biên tập video demo sản phẩm.

*(Mỗi thành viên commit bằng tài khoản GitHub cá nhân; commit message mô tả rõ thay đổi, tránh dùng chung chung như `update`, `fix`, `final`.)*

---

## 2. Mục tiêu, Phạm vi & Giới hạn sản phẩm

### Mục tiêu
Xây dựng ứng dụng Desktop trò chơi **Sudoku 9×9 trực tuyến dành cho 2 người chơi** theo mô hình **Client–Server sử dụng TCP Socket thuần**. Hai người chơi chạy ứng dụng Client ở các tiến trình/máy khác nhau, kết nối đến Server để tạo hoặc vào cùng một phòng chơi, nhận chung một đề Sudoku 9×9 cùng đồng hồ đếm ngược đồng bộ từ Server và thi đấu giải ô chữ theo thời gian thực.

### Phạm vi chức năng (In Scope)
- Cấu hình địa chỉ **IP, Port** của Server từ file `.env` hoặc nhập trực tiếp trên giao diện Client (không hard-code).
- Nhập nickname và tạo phòng chơi riêng tư (`CREATE_ROOM`) với mã phòng 6 ký tự hoặc tham gia phòng có sẵn (`JOIN_ROOM`).
- Sảnh chờ (`Waiting Lobby`) tự động bắt đầu trận đấu khi đủ 2 người chơi kết nối.
- Bảng Sudoku 9×9 trên giao diện Desktop (hỗ trợ nhập phím số và click chuột), kiểm tra nước đi hợp lệ phía Server.
- Đồng bộ tiến độ đối thủ theo thời gian thực (`X / 81` ô đã điền) mà không làm lộ các số đối thủ đang điền.
- Đồng hồ đếm ngược đồng bộ từ Server, xử lý thắng/thua/hòa và chơi lại.
- GUI hiển thị rõ trạng thái mạng: **Đang kết nối / Đang xử lý / Thành công / Thất bại hoặc Mất kết nối**; tác vụ mạng chạy trên luồng nền (`threading`) để không làm treo giao diện.
- Xử lý ngắt kết nối đột ngột, timeout cho thao tác mạng, kiểm tra dữ liệu đầu vào và ghi log sự kiện quan trọng phía Server.

### Giới hạn sản phẩm (Out of Scope)
- Không triển khai dưới dạng Web App / trình duyệt.
- Không triển khai bảng xếp hạng toàn cục (Leaderboard), hệ thống ELO hoặc đăng nhập mật khẩu phức tạp.
- Không hỗ trợ chế độ khán giả (Spectator) hay phòng nhiều hơn 2 người chơi.
- Không hỗ trợ chat voice/video hoặc lưu file replay chi tiết từng nước đi.

---

## 3. Công nghệ sử dụng

| Thành phần | Công nghệ |
| :--- | :--- |
| **Ngôn ngữ lập trình** | Python (`>= 3.10`) |
| **Giao tiếp mạng** | TCP Socket (`socket` + `threading`) với giao thức JSON có độ dài gói tin (Length-Prefixed Framing) |
| **Giao diện người dùng (Client GUI)** | Tkinter (Python Standard Library — Desktop App) |
| **Cơ sở dữ liệu (Server)** | PostgreSQL (`psycopg2-binary`) hoặc SQLite (`sqlite3`) |
| **Quản lý cấu hình & Log** | `python-dotenv`, `logging` |
| **Quản lý mã nguồn** | Git + GitHub |

---

## 4. Kiến trúc hệ thống & Giao tiếp mạng

### 4.1. Mô hình Client–Server
Hệ thống gồm các tiến trình độc lập giao tiếp qua mạng TCP/IP:
- **Server (`Code/Server`)**: Chạy trên một tiến trình riêng, mở TCP Socket lắng nghe kết nối, mỗi Client được phục vụ bởi một luồng (`threading`). Server giữ đáp án (`solution_board`), kiểm tra hợp lệ mọi nước đi, quản lý phòng chơi, tính thời gian và ghi log/CSDL.
- **Client (`Code/Client`)**: Ứng dụng Desktop Tkinter chạy trên các tiến trình/máy riêng biệt. Luồng chính (Main Thread) lo vẽ giao diện; luồng nền (`network_client.py`) lo gửi/nhận gói tin TCP để GUI luôn mượt, không bị đơ khi chờ mạng.
- **Shared (`Code/Shared`)**: Định nghĩa chung cấu trúc bản tin, mã lệnh, mã lỗi và hàm đóng gói/tách gói TCP giữa Server và Client.

```text
+-----------------------+                                  +---------------------------+
| Client 1 (Tkinter)    |  ---- TCP Socket (JSON) ------>  |                           |
| [Tiến trình / Máy 1]  |  <--- Length-Prefixed Frame ---  |  TCP Server (Python)      |
+-----------------------+                                  |  - Multi-thread Handler   |
                                                           |  - Room & Sudoku Logic    |
+-----------------------+                                  |  - Logger & Validator     |
| Client 2 (Tkinter)    |  ---- TCP Socket (JSON) ------>  +-------------+-------------+
| [Tiến trình / Máy 2]  |  <--- Length-Prefixed Frame ---                |
+-----------------------+                                                v
                                                           +---------------------------+
                                                           | Database (PostgreSQL /    |
                                                           | SQLite)                   |
                                                           +---------------------------+
```

### 4.2. Protocol, Port & Cấu trúc Message

- **Giao thức vận chuyển:** TCP (Stream Socket — đảm bảo thứ tự và độ tin cậy).
- **Port mặc định:** `5050` (cấu hình được qua `SERVER_HOST`, `SERVER_PORT` trong `.env`, không hard-code).
- **Kỹ thuật đóng gói (Framing):** Mỗi bản tin gồm **4 byte Header (Big-Endian `uint32`)** biểu thị độ dài phần thân + **Payload JSON UTF-8**. Server và Client đọc đủ số byte theo Header trước khi parse JSON, đảm bảo *dữ liệu chưa truyền hoàn tất không bị hiểu nhầm là dữ liệu hoàn chỉnh*.

```text
+----------------------------+-----------------------------------------------+
| 4-byte Length (uint32 BE)  | JSON Payload (UTF-8)                          |
+----------------------------+-----------------------------------------------+
```

#### Cấu trúc JSON Message mẫu
```json
{
  "action": "PLAYER_MOVE",
  "payload": {
    "room_code": "A7K2P9",
    "row": 0,
    "col": 2,
    "value": 5
  }
}
```

#### Danh sách các bản tin chính
| Chiều | `action` | Payload chính | Mục đích |
| :--- | :--- | :--- | :--- |
| Client → Server | `CREATE_ROOM` | `{ nickname }` | Yêu cầu tạo phòng mới, nhận `room_code` |
| Client → Server | `JOIN_ROOM` | `{ room_code, nickname }` | Tham gia phòng theo mã |
| Client → Server | `PLAYER_MOVE` | `{ room_code, row, col, value }` | Gửi nước đi hoặc xóa ô (`value = 0`) |
| Client → Server | `FORFEIT` | `{ room_code }` | Người chơi chủ động thoát/đầu hàng |
| Client ↔ Server | `PING` / `PONG` | `{ timestamp }` | Kiểm tra kết nối còn sống (heartbeat) |
| Server → Client | `ROOM_CREATED` | `{ room_code, status }` | Trả về mã phòng vừa tạo |
| Server → Client | `LOBBY_UPDATE` | `{ players, status }` | Cập nhật danh sách người chơi trong sảnh chờ |
| Server → Client | `GAME_START` | `{ board, duration_seconds, players }` | Gửi đề bài 9×9 và bắt đầu tính giờ |
| Server → Client | `MOVE_RESULT` | `{ row, col, value, is_correct, filled_count }` | Xác nhận nước đi cho người vừa đánh |
| Server → Client | `OPPONENT_PROGRESS` | `{ opponent_filled_count, progress_percent }` | Cập nhật tiến độ đối thủ (ẩn đáp án) |
| Server → Client | `GAME_OVER` | `{ winner, reason, results }` | Kết thúc trận (thắng / bỏ cuộc / hết giờ / đối thủ mất kết nối) |
| Server → Client | `ERROR` | `{ code, message }` | Báo lỗi rõ ràng khi dữ liệu không hợp lệ |

### 4.3. Quy trình kết nối, xử lý lỗi & bảo mật
1. **Thiết lập & Duy trì:** Client mở kết nối TCP có `connect timeout`; trong quá trình chơi, socket đặt `timeout` phù hợp để tránh treo vô hạn và phát hiện mất kết nối.
2. **Ngắt kết nối đột ngột:** Khi một Client rớt mạng hoặc đóng cửa sổ đột ngột, `client_handler.py` bắt ngoại lệ socket, giải phóng socket/tài nguyên, thông báo cho Client còn lại và không làm sập Server hay Client khác.
3. **Kiểm tra dữ liệu (Validation):** Server kiểm tra định dạng JSON, kiểm tra `row`/`col` trong `[0, 8]`, `value` trong `[0, 9]`, không cho phép sửa ô đề bài cố định; trả về `ERROR` nếu không hợp lệ.
4. **Bảo mật & Logging:** Không lưu password, secret hay private key trong source code (dùng `.env`). Server ghi log thời gian, kết nối, ngắt kết nối, lỗi và các thao tác chính vào `Code/Server/logs/` (không ghi thông tin bí mật).

---

## 5. Cấu trúc thư mục Repository

```text
online-sudoku-game/
├── Code/
│   ├── Server/                 # Tiến trình Server (Python TCP Socket)
│   │   ├── main.py             # Khởi động Server
│   │   ├── server.py           # Quản lý socket lắng nghe & phân luồng Client
│   │   ├── client_handler.py   # Xử lý request, validate dữ liệu, bắt lỗi ngắt kết nối
│   │   ├── room_manager.py     # Quản lý phòng chơi và trạng thái trận đấu
│   │   ├── sudoku_logic.py     # Sinh đề Sudoku 9x9 & kiểm tra đáp án phía Server
│   │   ├── database.py         # Lưu kết quả trận đấu vào CSDL
│   │   ├── logger.py           # Ghi log các sự kiện mạng & lỗi
│   │   ├── config.py           # Đọc cấu hình mạng/DB từ biến môi trường
│   │   ├── .env.example        # Mẫu cấu hình Server
│   │   ├── requirements.txt    # Thư viện Python cho Server
│   │   ├── logs/               # Thư mục log runtime (được ignore bởi .gitignore)
│   │   └── tests/              # Functional test, invalid/disconnect test, stress test
│   │
│   ├── Client/                 # Tiến trình Client (Desktop GUI Tkinter)
│   │   ├── main.py             # Mở ứng dụng Desktop Client
│   │   ├── network_client.py   # Giao tiếp TCP Socket trên thread riêng (không treo GUI)
│   │   ├── config.py           # Đọc cấu hình IP/Port/Timeout mặc định
│   │   ├── .env.example        # Mẫu cấu hình Client
│   │   ├── requirements.txt    # Thư viện Python cho Client
│   │   └── ui/                 # Các màn hình Tkinter (Home, Lobby, Game, Result)
│   │
│   └── Shared/                 # Code dùng chung giữa Server và Client
│       ├── protocol.py         # Đóng gói & tách gói tin TCP (4-byte header + JSON)
│       └── constants.py        # Tên action, mã lỗi, trạng thái phòng, timeout mặc định
│
├── DOCX/                       # Báo cáo Word (.docx), sơ đồ kiến trúc, bằng chứng test
│   ├── diagrams/
│   └── test_evidence/
├── Extra/                      # Tài liệu bổ sung, script DB, ảnh chụp, log kiểm thử
│   ├── db_scripts/
│   ├── screenshots/
│   └── test_logs/
├── PPTX/                       # Slide thuyết trình báo cáo
├── .gitignore                  # Loại trừ .env, secret, venv, __pycache__, file log/build
└── README.md                   # Tài liệu tổng quan dự án
```

---

## 6. Yêu cầu môi trường

- **Python:** `>= 3.10` (đã tích hợp sẵn `tkinter`, `socket`, `threading`, `json`, `struct`, `logging`)
- **Database:** PostgreSQL `>= 14` (hoặc SQLite cho môi trường kiểm thử cục bộ)
- **Git:** Phiên bản mới nhất

---

## 7. Cấu hình & Hướng dẫn chạy (Đang trong giai đoạn khởi tạo khung dự án)

> **Lưu ý:** Hiện tại repository đã tạo đầy đủ các thư mục và file cấu trúc nền tảng (chưa có code chi tiết bên trong). Sau khi nhóm hoàn thiện mã nguồn, chạy ứng dụng theo 2 tiến trình độc lập như sau:

### Bước 1: Clone repository & tạo môi trường ảo
```bash
git clone <url-repository>
cd online-sudoku-game
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
```

### Bước 2: Chạy Server (Tiến trình 1)
```bash
cd Code/Server
pip install -r requirements.txt
cp .env.example .env    # Cấu hình SERVER_HOST, SERVER_PORT, thông tin DB
python main.py
```

### Bước 3: Chạy Client 1 và Client 2 (Tiến trình 2 & 3 hoặc trên 2 máy qua mạng LAN)
Mở 2 cửa sổ terminal riêng:
```bash
cd Code/Client
pip install -r requirements.txt
cp .env.example .env    # Nhập IP và Port của máy chạy Server
python main.py
```
*(Nếu demo trên 2 máy trong cùng mạng LAN, điền IP LAN của máy Server vào `.env` hoặc trực tiếp trên giao diện kết nối của Client.)*

---

## 8. Kế hoạch kiểm thử (Testing)

| Loại kiểm thử | Mục tiêu | File / Nơi lưu bằng chứng |
| :--- | :--- | :--- |
| **Functional Test** | Kiểm tra toàn bộ chức năng: tạo phòng, vào phòng, chơi Sudoku, đồng hồ, thắng/thua/hòa | `Code/Server/tests/test_functional.py` |
| **Invalid Data & Disconnect Test** | Gửi gói tin sai định dạng/thiếu byte, mã phòng sai, ngắt kết nối đột ngột 1 Client | `Code/Server/tests/test_invalid_and_disconnect.py` |
| **Stress / Performance Test** | Chạy với ít nhất 2 mức tải khác nhau; đo thời gian phản hồi, throughput (msg/s), tỷ lệ lỗi, CPU/RAM | `Code/Server/tests/test_stress.py`, `Extra/test_logs/` |
