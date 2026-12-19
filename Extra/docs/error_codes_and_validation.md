# Quy ước mã lỗi, Validation & Xử lý ngoại lệ Socket (Server)

> Dùng chung với `Code/Shared/constants.py` (Đức) và `Code/Server/client_handler.py`, `logger.py`.

## 1. Định dạng bản tin lỗi

Server trả lỗi cho Client bằng action `ERROR` (theo README):

```json
{ "action": "ERROR", "payload": { "code": 3004, "name": "VALUE_OUT_OF_RANGE", "message": "value phải nằm trong khoảng 0-9" } }
```

- `code`: số nguyên theo bảng dưới (Client dùng để xử lý logic).
- `name`: tên hằng, trùng với tên trong `constants.py` (dùng khi debug).
- `message`: câu mô tả ngắn, không chứa dữ liệu nhạy cảm (không lộ đáp án, đường dẫn file, stack trace).

Nhóm mã: **1xxx** giao thức/định dạng · **2xxx** phòng chơi · **3xxx** ván chơi · **9xxx** lỗi hệ thống.

## 2. Bảng mã lỗi

| Code | Tên hằng | Khi nào xảy ra | Đóng kết nối? |
| :-: | :--- | :--- | :-: |
| 1001 | `INVALID_JSON` | Payload không parse được thành JSON | Không |
| 1002 | `INVALID_ENCODING` | Payload không phải UTF-8 hợp lệ | Không |
| 1003 | `MISSING_FIELD` | Thiếu `action`, `payload` hoặc field bắt buộc của action | Không |
| 1004 | `UNKNOWN_ACTION` | `action` không nằm trong danh sách cho phép | Không |
| 1005 | `INVALID_FIELD_TYPE` | Sai kiểu dữ liệu (vd `row` là chuỗi, là `true/false`, là số thực) | Không |
| 1006 | `INVALID_FRAME_LENGTH` | Header độ dài = 0 hoặc vượt `MAX_FRAME_SIZE` | **Có** (không còn đồng bộ được luồng byte) |
| 1007 | `MESSAGE_TOO_FREQUENT` | Gửi quá nhanh (nếu bật giới hạn tần suất) | Không |
| 2001 | `ROOM_NOT_FOUND` | `JOIN_ROOM` với mã phòng không tồn tại | Không |
| 2002 | `ROOM_FULL` | Phòng đã đủ 2 người | Không |
| 2003 | `INVALID_ROOM_CODE` | `room_code` sai định dạng (không phải 6 ký tự `A-Z0-9`) | Không |
| 2004 | `ALREADY_IN_ROOM` | Client đã ở trong một phòng mà còn tạo/vào phòng khác | Không |
| 2005 | `NOT_IN_ROOM` | Gửi `PLAYER_MOVE`/`FORFEIT` khi chưa thuộc phòng đó | Không |
| 2006 | `INVALID_NICKNAME` | Nickname rỗng, quá dài hoặc chứa ký tự điều khiển | Không |
| 3001 | `GAME_NOT_STARTED` | Gửi nước đi khi trận chưa bắt đầu | Không |
| 3002 | `GAME_ALREADY_FINISHED` | Gửi nước đi sau khi trận đã kết thúc | Không |
| 3003 | `CELL_OUT_OF_RANGE` | `row` hoặc `col` ngoài `[0, 8]` | Không |
| 3004 | `VALUE_OUT_OF_RANGE` | `value` ngoài `[0, 9]` | Không |
| 3005 | `CELL_IS_FIXED` | Sửa ô đề bài cố định | Không |
| 9001 | `INTERNAL_ERROR` | Lỗi không lường trước trong Server | Có (chỉ Client đó) |
| 9002 | `IDLE_TIMEOUT` | Client im lặng quá thời gian cho phép | Có |
| 9003 | `SERVER_SHUTTING_DOWN` | Server đang tắt | Có |

**Lưu ý:** điền sai số (đúng phạm vi nhưng không khớp đáp án) **không phải lỗi**. Server vẫn trả `MOVE_RESULT` với `is_correct = false`.

## 3. Quy tắc kiểm tra dữ liệu đầu vào (Schema validation)

Thứ tự kiểm tra: **frame → JSON → khung bản tin → field của từng action → trạng thái phòng/ván**. Dừng ở lỗi đầu tiên và trả đúng một mã lỗi.

### 3.1. Khung chung

| Mục | Quy tắc | Mã lỗi |
| :--- | :--- | :-: |
| Độ dài frame | `1 ≤ length ≤ MAX_FRAME_SIZE` (đề xuất 64 KB) | 1006 |
| Giải mã | UTF-8 hợp lệ | 1002 |
| JSON | Parse được và kết quả là object (`dict`) | 1001 |
| `action` | Bắt buộc, kiểu chuỗi, thuộc danh sách action Client được phép gửi | 1003 / 1004 |
| `payload` | Bắt buộc, kiểu object (kể cả khi rỗng) | 1003 / 1005 |

Action Client được phép gửi: `CREATE_ROOM`, `JOIN_ROOM`, `PLAYER_MOVE`, `FORFEIT`, `PING`. Các action của Server (`GAME_START`, `ROOM_CREATED`...) mà Client gửi lên cũng bị coi là `UNKNOWN_ACTION`.

### 3.2. Field theo từng action

| Action | Field bắt buộc | Quy tắc |
| :--- | :--- | :--- |
| `CREATE_ROOM` | `nickname` | chuỗi, sau `strip()` dài 1–20 ký tự, `isprintable()` |
| `JOIN_ROOM` | `room_code`, `nickname` | `room_code` khớp `^[A-Z0-9]{6}$` (tự `upper()` trước khi so); `nickname` như trên |
| `PLAYER_MOVE` | `room_code`, `row`, `col`, `value` | `row`, `col`: số nguyên `0–8`; `value`: số nguyên `0–9` (`0` = xóa ô) |
| `FORFEIT` | `room_code` | như trên |
| `PING` | `timestamp` | số (int/float) |

**Bẫy cần nhớ:** trong Python `True`/`False` là kiểu con của `int`. Phải loại `bool` ra khi kiểm tra số nguyên, nếu không `row = true` sẽ lọt qua và bị hiểu là `1`.

```python
def is_strict_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)
```

### 3.3. Kiểm tra theo trạng thái (sau khi schema hợp lệ)

1. Client đã ở trong phòng `room_code` này chưa (2005).
2. Ván đã bắt đầu / chưa kết thúc (3001 / 3002).
3. Ô `(row, col)` không phải ô đề bài cố định (3005).

Các bước này cần `room_manager.py` của Lực; Tuần 4 sẽ ghép vào.

## 4. Khung xử lý ngoại lệ socket trong `client_handler.py`

Nguyên tắc: **lỗi của một Client chỉ ảnh hưởng đúng Client đó**; Server và các Client khác vẫn chạy.

| Tình huống | Cách nhận biết | Hành động | Mức log |
| :--- | :--- | :--- | :-: |
| Client đóng kết nối bình thường | `recv` trả về rỗng (EOF) | Dọn dẹp, báo đối thủ | INFO |
| Client rớt mạng / tắt ngang | `ConnectionResetError`, `BrokenPipeError`, `ConnectionAbortedError` | Dọn dẹp, báo đối thủ | WARNING |
| Im lặng quá hạn | `socket.timeout` / `TimeoutError` | Gửi `ERROR 9002` (cố gắng), đóng, dọn dẹp | WARNING |
| Frame sai độ dài | `ValueError` từ `protocol.py` | Gửi `ERROR 1006`, đóng | WARNING |
| JSON hỏng / thiếu field / sai kiểu | `json.JSONDecodeError`, `UnicodeDecodeError`, lỗi validate | Gửi `ERROR` tương ứng, **giữ kết nối** | WARNING |
| Lỗi bất ngờ khác | `Exception` | Ghi log kèm stack trace, gửi `ERROR 9001` (cố gắng), đóng riêng Client này | ERROR |

Khung đề xuất:

```python
def handle(self):
    addr = format_addr(self.addr)
    log_event(log, logging.INFO, LogEvent.CLIENT_CONNECTED, addr=addr)
    reason = "closed"
    try:
        self.sock.settimeout(CLIENT_IDLE_TIMEOUT)
        while self.running:
            try:
                message = recv_message(self.sock)          # protocol.py
            except (InvalidFrameError):                    # 1006 -> đóng
                self.send_error(INVALID_FRAME_LENGTH); reason = "bad_frame"; break
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                self.send_error(INVALID_JSON); continue    # giữ kết nối
            if message is None:                            # EOF
                reason = "eof"; break
            self.dispatch(validate(message))
    except socket.timeout:
        reason = "idle_timeout"; self.send_error(IDLE_TIMEOUT, best_effort=True)
        log_event(log, logging.WARNING, LogEvent.CLIENT_TIMEOUT, addr=addr)
    except (ConnectionError, OSError) as exc:
        reason = "socket_error"
        log_event(log, logging.WARNING, LogEvent.SOCKET_ERROR, addr=addr, error=type(exc).__name__)
    except Exception:
        reason = "internal_error"
        log_exception(log, addr=addr)
        self.send_error(INTERNAL_ERROR, best_effort=True)
    finally:
        self.cleanup()          # đóng socket, rời phòng, báo đối thủ
        log_event(log, logging.INFO, LogEvent.CLIENT_DISCONNECTED, addr=addr, reason=reason)
```

Ghi chú:
- `send_error(..., best_effort=True)` bọc `try/except OSError` vì socket có thể đã chết.
- `cleanup()` phải **idempotent** (gọi hai lần không lỗi) và nằm trong `finally`.
- Heartbeat đề xuất: Client gửi `PING` mỗi 15 giây; Server đặt `CLIENT_IDLE_TIMEOUT = 60` giây.

## 5. Quy ước log

### 5.1. Định dạng

```
<thời gian> | <MỨC> | <logger> | <thread> | event=<SU_KIEN> key=value key=value
```

Ví dụ:

```
2026-12-18 14:03:22,123 | INFO    | sudoku.client_handler | Thread-3 | event=CLIENT_CONNECTED addr=127.0.0.1:53422
2026-12-18 14:03:40,871 | WARNING | sudoku.client_handler | Thread-3 | event=VALIDATION_ERROR addr=127.0.0.1:53422 code=3004 detail="value=10"
2026-12-18 14:05:02,004 | INFO    | sudoku.client_handler | Thread-3 | event=CLIENT_DISCONNECTED addr=127.0.0.1:53422 reason=eof
```

File: `Code/Server/logs/server.log`, xoay vòng 5 MB × 5 file (đã nằm trong `.gitignore`, không commit).

### 5.2. Mức log

| Mức | Dùng cho |
| :--- | :--- |
| DEBUG | Chi tiết từng bản tin (chỉ bật khi gỡ lỗi) |
| INFO | Kết nối/ngắt kết nối, tạo phòng, vào phòng, bắt đầu/kết thúc ván, khởi động/tắt Server |
| WARNING | Dữ liệu sai, timeout, Client rớt mạng |
| ERROR | Lỗi không lường trước (kèm stack trace) |

### 5.3. Tên sự kiện (`LogEvent` trong `logger.py`)

`SERVER_START`, `SERVER_STOP`, `CLIENT_CONNECTED`, `CLIENT_DISCONNECTED`, `CLIENT_TIMEOUT`, `REQUEST_RECEIVED`, `PROTOCOL_ERROR`, `VALIDATION_ERROR`, `SOCKET_ERROR`, `UNHANDLED_EXCEPTION`, `ROOM_CREATED`, `PLAYER_JOINED`, `GAME_START`, `GAME_OVER`.

### 5.4. Không được ghi vào log

- Password, token, secret, thông tin kết nối DB (key chứa `password`, `secret`, `token`, `api_key`, `private_key`, `db_pass` tự bị thay bằng `***`).
- Đáp án Sudoku (`solution_board`, key chứa `solution` tự bị che) và các số đối thủ đang điền.
- Dữ liệu từ Client luôn được loại ký tự điều khiển và cắt tối đa 200 ký tự trước khi ghi (chống chèn dòng log giả).

## 6. Việc cần thống nhất với các bạn

- **Đức** (`constants.py`): đưa bảng mã lỗi mục 2 vào `constants.py`; chốt `MAX_FRAME_SIZE`, `CLIENT_IDLE_TIMEOUT`; `protocol.py` ném ngoại lệ riêng khi frame sai (đề xuất `InvalidFrameError`).
- **Lực** (`room_manager.py`): chốt alphabet mã phòng 6 ký tự (đang validate `A-Z0-9`).
- **Long** (Client): xử lý `ERROR` theo `code`, đặc biệt các mã có đóng kết nối (1006, 9001, 9002, 9003).
