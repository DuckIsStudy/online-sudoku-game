"""Các hằng số dùng chung giữa Server và Client cho Online Multiplayer Sudoku."""

from enum import IntEnum

# ==========================================
# Giao diện Client (Tkinter Theme)
# ==========================================
THEME = {
    # Background
    "bg_main": "#FFF5F7",
    "bg_card": "#FFFFFF",
    "bg_unit": "#FCE7F3",
    "bg_selected": "#FBCFE8",

    # Buttons
    "btn_primary": "#EC4899",
    "btn_primary_hover": "#DB2777",
    "btn_secondary": "#FCE7F3",
    "btn_secondary_hover": "#FBCFE8",

    # Text
    "text_title": "#831843",
    "text_main": "#500724",
    "text_muted": "#9D174D",

    # Border
    "border": "#F9A8D4",

    # Status
    "error": "#DC2626",
    "success": "#16A34A",
}

# ==========================================
# Tên bản tin (Action Constants)
# ==========================================
# Client <-> Server (Lobby & Auth đang dùng trong UI Client)
MSG_LOGIN = "LOGIN"
MSG_LOGIN_OK = "LOGIN_OK"
MSG_CREATE_ROOM = "CREATE_ROOM"
MSG_JOIN_ROOM = "JOIN_ROOM"
MSG_ROOM_CREATED = "ROOM_CREATED"
MSG_ROOM_JOINED = "ROOM_JOINED"
MSG_ROOM_UPDATE = "ROOM_UPDATE"
MSG_LOBBY_UPDATE = "LOBBY_UPDATE"
MSG_OPPONENT_LEFT = "OPPONENT_LEFT"
MSG_READY = "READY"
MSG_SET_DIFFICULTY = "SET_DIFFICULTY"

# Client <-> Server (Gameplay & Heartbeat theo README / Validation spec)
MSG_GAME_START = "GAME_START"
MSG_PLAYER_MOVE = "PLAYER_MOVE"
MSG_MOVE_RESULT = "MOVE_RESULT"
MSG_OPPONENT_PROGRESS = "OPPONENT_PROGRESS"
MSG_FORFEIT = "FORFEIT"
MSG_GAME_OVER = "GAME_OVER"
MSG_PING = "PING"
MSG_PONG = "PONG"
MSG_ERROR = "ERROR"

# Danh sách action Client được phép gửi lên Server
CLIENT_ALLOWED_ACTIONS = frozenset({
    MSG_LOGIN,
    MSG_CREATE_ROOM,
    MSG_JOIN_ROOM,
    MSG_READY,
    MSG_SET_DIFFICULTY,
    MSG_PLAYER_MOVE,
    MSG_FORFEIT,
    MSG_PING,
})

# ==========================================
# Tham số giao thức TCP & Mạng mặc định
# ==========================================
HEADER_FORMAT = "!I"  # 4-byte unsigned int (Big-Endian)
HEADER_SIZE = 4

DEFAULT_SERVER_HOST = "0.0.0.0"
DEFAULT_CLIENT_HOST = "127.0.0.1"
DEFAULT_SERVER_PORT = 5050
DEFAULT_BACKLOG = 16
DEFAULT_MAX_CLIENTS = 100
DEFAULT_MAX_FRAME_SIZE = 65536  # 64 KB

DEFAULT_CONNECT_TIMEOUT = 5.0
DEFAULT_SOCKET_TIMEOUT = 30.0
DEFAULT_CLIENT_IDLE_TIMEOUT = 60.0
DEFAULT_HEARTBEAT_INTERVAL = 15.0

# ==========================================
# Quy ước phòng chơi & Ván đấu
# ==========================================
ROOM_CODE_LENGTH = 6
ROOM_CODE_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
MAX_PLAYERS_PER_ROOM = 2

NICKNAME_MIN_LENGTH = 1
NICKNAME_MAX_LENGTH = 20

DEFAULT_GAME_DURATION_SECONDS = 600  # 10 phút
SUDOKU_GRID_SIZE = 9
SUDOKU_TOTAL_CELLS = 81

# Trạng thái phòng (khớp Extra/db_scripts/init_db.sql)
ROOM_STATUS_WAITING = "waiting"
ROOM_STATUS_PLAYING = "playing"
ROOM_STATUS_FINISHED = "finished"
ROOM_STATUS_ABANDONED = "abandoned"

# Lý do kết thúc trận đấu
END_REASON_COMPLETED = "completed"
END_REASON_TIMEOUT = "timeout"
END_REASON_FORFEIT = "forfeit"
END_REASON_DISCONNECT = "disconnect"
END_REASON_ROOM_CLOSED = "room_closed"

# ==========================================
# Mã lỗi chuẩn (khớp Extra/docs/error_codes_and_validation.md)
# ==========================================
class ErrorCode(IntEnum):
    """Bảng mã lỗi giao thức và nghiệp vụ phía Server."""

    # 1xxx - Giao thức / Định dạng
    INVALID_JSON = 1001
    INVALID_ENCODING = 1002
    MISSING_FIELD = 1003
    UNKNOWN_ACTION = 1004
    INVALID_FIELD_TYPE = 1005
    INVALID_FRAME_LENGTH = 1006
    MESSAGE_TOO_FREQUENT = 1007

    # 2xxx - Phòng chơi
    ROOM_NOT_FOUND = 2001
    ROOM_FULL = 2002
    INVALID_ROOM_CODE = 2003
    ALREADY_IN_ROOM = 2004
    NOT_IN_ROOM = 2005
    INVALID_NICKNAME = 2006

    # 3xxx - Ván chơi
    GAME_NOT_STARTED = 3001
    GAME_ALREADY_FINISHED = 3002
    CELL_OUT_OF_RANGE = 3003
    VALUE_OUT_OF_RANGE = 3004
    CELL_IS_FIXED = 3005

    # 9xxx - Hệ thống
    INTERNAL_ERROR = 9001
    IDLE_TIMEOUT = 9002
    SERVER_SHUTTING_DOWN = 9003


# Export hằng số top-level để import trực tiếp nếu cần
INVALID_JSON = int(ErrorCode.INVALID_JSON)
INVALID_ENCODING = int(ErrorCode.INVALID_ENCODING)
MISSING_FIELD = int(ErrorCode.MISSING_FIELD)
UNKNOWN_ACTION = int(ErrorCode.UNKNOWN_ACTION)
INVALID_FIELD_TYPE = int(ErrorCode.INVALID_FIELD_TYPE)
INVALID_FRAME_LENGTH = int(ErrorCode.INVALID_FRAME_LENGTH)
MESSAGE_TOO_FREQUENT = int(ErrorCode.MESSAGE_TOO_FREQUENT)

ROOM_NOT_FOUND = int(ErrorCode.ROOM_NOT_FOUND)
ROOM_FULL = int(ErrorCode.ROOM_FULL)
INVALID_ROOM_CODE = int(ErrorCode.INVALID_ROOM_CODE)
ALREADY_IN_ROOM = int(ErrorCode.ALREADY_IN_ROOM)
NOT_IN_ROOM = int(ErrorCode.NOT_IN_ROOM)
INVALID_NICKNAME = int(ErrorCode.INVALID_NICKNAME)

GAME_NOT_STARTED = int(ErrorCode.GAME_NOT_STARTED)
GAME_ALREADY_FINISHED = int(ErrorCode.GAME_ALREADY_FINISHED)
CELL_OUT_OF_RANGE = int(ErrorCode.CELL_OUT_OF_RANGE)
VALUE_OUT_OF_RANGE = int(ErrorCode.VALUE_OUT_OF_RANGE)
CELL_IS_FIXED = int(ErrorCode.CELL_IS_FIXED)

INTERNAL_ERROR = int(ErrorCode.INTERNAL_ERROR)
IDLE_TIMEOUT = int(ErrorCode.IDLE_TIMEOUT)
SERVER_SHUTTING_DOWN = int(ErrorCode.SERVER_SHUTTING_DOWN)

ERROR_NAMES = {int(code): code.name for code in ErrorCode}

# Các mã lỗi buộc Server đóng kết nối ngay với Client vi phạm
FATAL_ERROR_CODES = frozenset({
    INVALID_FRAME_LENGTH,
    INTERNAL_ERROR,
    IDLE_TIMEOUT,
    SERVER_SHUTTING_DOWN,
})
