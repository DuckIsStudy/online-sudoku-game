"""Giao thức đóng gói và tách bản tin JSON qua TCP (4-byte Length-Prefixed Framing)."""

from __future__ import annotations

import json
import socket
import struct
from typing import Any, Dict, Optional

try:
    from Code.Shared.constants import (
        DEFAULT_MAX_FRAME_SIZE,
        ERROR_NAMES,
        HEADER_FORMAT,
        HEADER_SIZE,
        MSG_ERROR,
    )
except ImportError:
    from Shared.constants import (
        DEFAULT_MAX_FRAME_SIZE,
        ERROR_NAMES,
        HEADER_FORMAT,
        HEADER_SIZE,
        MSG_ERROR,
    )


class ProtocolError(Exception):
    """Lỗi chung của lớp giao thức đóng gói/tách bản tin TCP."""


class InvalidFrameError(ProtocolError):
    """Frame sai độ dài (0 hoặc vượt giới hạn) hoặc bị cắt ngang giữa chừng (EOF)."""


class MessageTooLargeError(InvalidFrameError):
    """Bản tin đầu ra rỗng hoặc vượt quá max_frame_size cho phép."""


class InvalidJsonError(ProtocolError):
    """Dữ liệu sau giải mã UTF-8 không phải JSON object hợp lệ."""


def build_message(action: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Tạo dictionary bản tin chuẩn gồm action và payload."""
    if not isinstance(action, str) or not action.strip():
        raise ValueError("action phải là chuỗi khác rỗng.")
    if payload is not None and not isinstance(payload, dict):
        raise TypeError("payload phải là dict hoặc None.")
    return {
        "action": action,
        "payload": payload if payload is not None else {},
    }


def build_error(code: int, message: str, name: Optional[str] = None) -> Dict[str, Any]:
    """Tạo bản tin ERROR chuẩn khớp Extra/docs/error_codes_and_validation.md."""
    error_name = name or ERROR_NAMES.get(int(code), "UNKNOWN_ERROR")
    return build_message(
        MSG_ERROR,
        {
            "code": int(code),
            "name": error_name,
            "message": str(message),
        },
    )


def _decode_json_body(body: bytes) -> Dict[str, Any]:
    """Giải mã UTF-8 và parse JSON object từ phần thân bản tin.

    Giữ nguyên UnicodeDecodeError / json.JSONDecodeError để tầng xử lý phân biệt mã 1002 và 1001.
    """
    decoded = body.decode("utf-8")
    parsed = json.loads(decoded)
    if not isinstance(parsed, dict):
        raise InvalidJsonError("JSON payload phải là một object (dict).")
    return parsed


def pack_frame(
    data: Dict[str, Any],
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE,
) -> bytes:
    """Đóng gói dict thành frame TCP: 4-byte Big-Endian length + JSON UTF-8."""
    if not isinstance(data, dict):
        raise TypeError("Dữ liệu đóng gói phải là dict.")
    if max_frame_size <= 0:
        raise ValueError("max_frame_size phải lớn hơn 0.")

    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    if len(body) == 0 or len(body) > max_frame_size:
        raise MessageTooLargeError(
            f"Kích thước bản tin ({len(body)} bytes) vượt quá giới hạn {max_frame_size} bytes."
        )
    return struct.pack(HEADER_FORMAT, len(body)) + body


def unpack_frame(
    frame_bytes: bytes,
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE,
) -> Dict[str, Any]:
    """Tách 1 frame hoàn chỉnh (header + body) thành dict JSON."""
    if len(frame_bytes) < HEADER_SIZE:
        raise InvalidFrameError("Frame quá ngắn, không đủ 4 byte header.")

    (length,) = struct.unpack(HEADER_FORMAT, frame_bytes[:HEADER_SIZE])
    if length == 0 or length > max_frame_size:
        raise InvalidFrameError(f"Độ dài frame không hợp lệ: {length} bytes.")

    body = frame_bytes[HEADER_SIZE:]
    if len(body) != length:
        raise InvalidFrameError(
            f"Độ dài thân bản tin không khớp header: kỳ vọng {length}, thực tế {len(body)}."
        )
    return _decode_json_body(body)


def encode_message(
    action: str,
    payload: Optional[Dict[str, Any]] = None,
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE,
) -> bytes:
    """Đóng gói nhanh (action, payload) thành bytes sẵn sàng gửi qua TCP."""
    return pack_frame(build_message(action, payload), max_frame_size=max_frame_size)


def send_raw(
    sock: socket.socket,
    data: Dict[str, Any],
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE,
) -> None:
    """Gửi toàn bộ 1 bản tin dict qua TCP socket."""
    frame = pack_frame(data, max_frame_size=max_frame_size)
    sock.sendall(frame)


def send_message(
    sock: socket.socket,
    action: str,
    payload: Optional[Dict[str, Any]] = None,
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE,
) -> None:
    """Đóng gói và gửi bản tin (action, payload) qua TCP socket."""
    send_raw(sock, build_message(action, payload), max_frame_size=max_frame_size)


def recv_exact(
    sock: socket.socket,
    num_bytes: int,
    allow_clean_eof: bool = False,
) -> Optional[bytes]:
    """Đọc chính xác num_bytes từ TCP stream để xử lý gói tin bị phân mảnh.

    Trả về None chỉ khi kết nối đóng sạch (EOF) trước khi đọc được byte nào
    và allow_clean_eof=True. Nếu mất kết nối giữa chừng sẽ ném InvalidFrameError.
    """
    if num_bytes < 0:
        raise ValueError("num_bytes không được âm.")
    if num_bytes == 0:
        return b""

    chunks = []
    bytes_read = 0
    while bytes_read < num_bytes:
        chunk = sock.recv(num_bytes - bytes_read)
        if not chunk:
            if bytes_read == 0 and allow_clean_eof:
                return None
            raise InvalidFrameError(
                f"Kết nối bị đóng khi đang đọc dở dữ liệu ({bytes_read}/{num_bytes} bytes)."
            )
        chunks.append(chunk)
        bytes_read += len(chunk)

    return b"".join(chunks)


def recv_message(
    sock: socket.socket,
    max_frame_size: int = DEFAULT_MAX_FRAME_SIZE,
) -> Optional[Dict[str, Any]]:
    """Đọc 1 bản tin JSON hoàn chỉnh từ TCP socket; trả về None nếu gặp EOF sạch.

    Ngoại lệ có thể ném ra:
    - InvalidFrameError: header length == 0, > max_frame_size, hoặc EOF giữa chừng.
    - UnicodeDecodeError: payload không phải UTF-8 hợp lệ.
    - json.JSONDecodeError / InvalidJsonError: JSON lỗi cú pháp hoặc không phải object.
    """
    if max_frame_size <= 0:
        raise ValueError("max_frame_size phải lớn hơn 0.")

    header = recv_exact(sock, HEADER_SIZE, allow_clean_eof=True)
    if header is None:
        return None

    (length,) = struct.unpack(HEADER_FORMAT, header)
    if length == 0 or length > max_frame_size:
        raise InvalidFrameError(
            f"Độ dài frame không hợp lệ: {length} bytes (giới hạn {max_frame_size})."
        )

    body = recv_exact(sock, length, allow_clean_eof=False)
    assert body is not None
    return _decode_json_body(body)
