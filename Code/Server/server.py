"""TCP Server đa luồng cho trò chơi Online Multiplayer Sudoku."""

from __future__ import annotations

import json
import logging
import socket
import threading
from typing import Callable, Dict, Optional, Set, Tuple

try:
    from Code.Server.config import ServerConfig, load_config
    from Code.Server.logger import LogEvent, format_addr, get_logger, log_event, log_exception
    from Code.Shared.constants import (
        CLIENT_ALLOWED_ACTIONS,
        IDLE_TIMEOUT,
        INTERNAL_ERROR,
        INVALID_ENCODING,
        INVALID_FRAME_LENGTH,
        INVALID_JSON,
        MSG_PING,
        MSG_PONG,
        SERVER_SHUTTING_DOWN,
        UNKNOWN_ACTION,
    )
    from Code.Shared.protocol import (
        InvalidFrameError,
        InvalidJsonError,
        build_error,
        recv_message,
        send_message,
        send_raw,
    )
except ImportError:
    from config import ServerConfig, load_config
    from logger import LogEvent, format_addr, get_logger, log_event, log_exception
    from Shared.constants import (
        CLIENT_ALLOWED_ACTIONS,
        IDLE_TIMEOUT,
        INTERNAL_ERROR,
        INVALID_ENCODING,
        INVALID_FRAME_LENGTH,
        INVALID_JSON,
        MSG_PING,
        MSG_PONG,
        SERVER_SHUTTING_DOWN,
        UNKNOWN_ACTION,
    )
    from Shared.protocol import (
        InvalidFrameError,
        InvalidJsonError,
        build_error,
        recv_message,
        send_message,
        send_raw,
    )

ClientAddr = Tuple[str, int]
ClientHandlerFn = Callable[[socket.socket, ClientAddr, "TCPServer"], None]


def safe_close_socket(sock: Optional[socket.socket]) -> None:
    """Đóng socket an toàn (idempotent), bỏ qua lỗi nếu socket đã đóng trước đó."""
    if sock is None:
        return
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    try:
        sock.close()
    except OSError:
        pass


class TCPServer:
    """TCP Server đa luồng: accept kết nối, tạo thread riêng cho mỗi Client và dọn dẹp sạch."""

    def __init__(
        self,
        config: Optional[ServerConfig] = None,
        client_handler: Optional[ClientHandlerFn] = None,
    ) -> None:
        self.config = config or load_config()
        self.config.validate()
        self.logger = get_logger("server")
        self._client_handler = client_handler or self._default_client_handler

        self._server_sock: Optional[socket.socket] = None
        self._stop_event = threading.Event()
        self._accept_thread: Optional[threading.Thread] = None

        self._clients_lock = threading.Lock()
        self._active_clients: Dict[int, socket.socket] = {}
        self._client_threads: Set[threading.Thread] = set()

    @property
    def is_running(self) -> bool:
        """Trả về True nếu Server đang mở socket lắng nghe và chưa nhận lệnh dừng."""
        return self._server_sock is not None and not self._stop_event.is_set()

    @property
    def bound_address(self) -> Optional[ClientAddr]:
        """Trả về (host, port) thực tế mà Server đang bind (hữu ích khi dùng port=0)."""
        if self._server_sock is None:
            return None
        try:
            addr = self._server_sock.getsockname()
            return (str(addr[0]), int(addr[1]))
        except OSError:
            return None

    @property
    def active_client_count(self) -> int:
        """Số lượng Client đang giữ kết nối hiện tại."""
        with self._clients_lock:
            return len(self._active_clients)

    def start(self) -> None:
        """Mở TCP socket, bind địa chỉ/port và bắt đầu lắng nghe kết nối."""
        if self._server_sock is not None:
            raise RuntimeError("TCPServer đã được khởi động trước đó.")

        self._stop_event.clear()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((self.config.host, self.config.port))
            sock.listen(self.config.backlog)
            # Timeout ngắn để vòng lặp accept kiểm tra cờ stop_event định kỳ
            sock.settimeout(0.5)
        except OSError:
            safe_close_socket(sock)
            raise

        self._server_sock = sock
        bound = self.bound_address
        log_event(
            self.logger,
            logging.INFO,
            LogEvent.SERVER_START,
            host=bound[0] if bound else self.config.host,
            port=bound[1] if bound else self.config.port,
            max_clients=self.config.max_clients,
        )

    def serve_forever(self) -> None:
        """Khởi động (nếu chưa mở) và chạy vòng lặp accept trên luồng gọi."""
        if self._server_sock is None:
            self.start()

        try:
            self._accept_loop()
        finally:
            self.stop()

    def start_in_background(self) -> threading.Thread:
        """Khởi động Server và chạy vòng lặp accept trên một background thread."""
        if self._server_sock is None:
            self.start()

        thread = threading.Thread(
            target=self._accept_loop,
            name="TCPServer-Accept",
            daemon=True,
        )
        self._accept_thread = thread
        thread.start()
        return thread

    def _accept_loop(self) -> None:
        """Vòng lặp chấp nhận kết nối TCP mới và cấp phát luồng xử lý riêng."""
        while not self._stop_event.is_set():
            server_sock = self._server_sock
            if server_sock is None:
                break

            try:
                client_sock, addr = server_sock.accept()
            except socket.timeout:
                continue
            except OSError as exc:
                if self._stop_event.is_set():
                    break
                log_event(
                    self.logger,
                    logging.WARNING,
                    LogEvent.SOCKET_ERROR,
                    phase="accept",
                    error=type(exc).__name__,
                )
                break

            self._dispatch_client(client_sock, addr)

    def _dispatch_client(self, client_sock: socket.socket, addr: ClientAddr) -> None:
        """Kiểm tra giới hạn kết nối và tạo thread riêng phục vụ Client vừa kết nối."""
        addr_str = format_addr(addr)

        with self._clients_lock:
            if self._stop_event.is_set():
                safe_close_socket(client_sock)
                return

            if len(self._active_clients) >= self.config.max_clients:
                log_event(
                    self.logger,
                    logging.WARNING,
                    LogEvent.SOCKET_ERROR,
                    addr=addr_str,
                    reason="max_clients_reached",
                    max_clients=self.config.max_clients,
                )
                self._send_error_best_effort(
                    client_sock,
                    SERVER_SHUTTING_DOWN,
                    "Server đã đạt số lượng kết nối tối đa.",
                )
                safe_close_socket(client_sock)
                return

            sock_id = id(client_sock)
            self._active_clients[sock_id] = client_sock
            thread = threading.Thread(
                target=self._run_client_session,
                args=(sock_id, client_sock, addr),
                name=f"Client-{addr_str}",
                daemon=True,
            )
            self._client_threads.add(thread)

        thread.start()

    def _run_client_session(
        self,
        sock_id: int,
        client_sock: socket.socket,
        addr: ClientAddr,
    ) -> None:
        """Bọc phiên làm việc của từng Client để đảm bảo luôn giải phóng socket & thread."""
        current_thread = threading.current_thread()
        try:
            self._client_handler(client_sock, addr, self)
        except Exception:
            log_exception(self.logger, addr=format_addr(addr))
            self._send_error_best_effort(
                client_sock,
                INTERNAL_ERROR,
                "Lỗi nội bộ phía Server.",
            )
        finally:
            with self._clients_lock:
                self._active_clients.pop(sock_id, None)
                self._client_threads.discard(current_thread)
            safe_close_socket(client_sock)

    def _default_client_handler(
        self,
        client_sock: socket.socket,
        addr: ClientAddr,
        _server: "TCPServer",
    ) -> None:
        """Bộ xử lý cơ bản trước khi ghép client_handler.py đầy đủ: nhận bản tin, PING/PONG và dọn dẹp."""
        addr_str = format_addr(addr)
        log_event(self.logger, logging.INFO, LogEvent.CLIENT_CONNECTED, addr=addr_str)
        reason = "closed"

        try:
            client_sock.settimeout(self.config.client_idle_timeout)
            while not self._stop_event.is_set():
                try:
                    message = recv_message(client_sock, max_frame_size=self.config.max_frame_size)
                except InvalidFrameError:
                    reason = "bad_frame"
                    log_event(
                        self.logger,
                        logging.WARNING,
                        LogEvent.PROTOCOL_ERROR,
                        addr=addr_str,
                        code=INVALID_FRAME_LENGTH,
                    )
                    self._send_error_best_effort(
                        client_sock,
                        INVALID_FRAME_LENGTH,
                        "Độ dài frame không hợp lệ.",
                    )
                    break
                except UnicodeDecodeError:
                    log_event(
                        self.logger,
                        logging.WARNING,
                        LogEvent.PROTOCOL_ERROR,
                        addr=addr_str,
                        code=INVALID_ENCODING,
                    )
                    self._send_error_best_effort(
                        client_sock,
                        INVALID_ENCODING,
                        "Payload không phải UTF-8 hợp lệ.",
                    )
                    continue
                except (json.JSONDecodeError, InvalidJsonError):
                    log_event(
                        self.logger,
                        logging.WARNING,
                        LogEvent.PROTOCOL_ERROR,
                        addr=addr_str,
                        code=INVALID_JSON,
                    )
                    self._send_error_best_effort(
                        client_sock,
                        INVALID_JSON,
                        "Payload không phải JSON object hợp lệ.",
                    )
                    continue

                if message is None:
                    reason = "eof"
                    break

                action = message.get("action")
                payload = message.get("payload")

                if action == MSG_PING:
                    timestamp = payload.get("timestamp") if isinstance(payload, dict) else None
                    send_message(
                        client_sock,
                        MSG_PONG,
                        {"timestamp": timestamp} if timestamp is not None else {},
                        max_frame_size=self.config.max_frame_size,
                    )
                elif action in CLIENT_ALLOWED_ACTIONS:
                    self._send_error_best_effort(
                        client_sock,
                        UNKNOWN_ACTION,
                        f"Action '{action}' chưa được kích hoạt trong chế độ server cơ bản.",
                    )
                else:
                    self._send_error_best_effort(
                        client_sock,
                        UNKNOWN_ACTION,
                        f"Action '{action}' không hợp lệ.",
                    )
        except socket.timeout:
            reason = "idle_timeout"
            log_event(self.logger, logging.WARNING, LogEvent.CLIENT_TIMEOUT, addr=addr_str)
            self._send_error_best_effort(
                client_sock,
                IDLE_TIMEOUT,
                "Kết nối đóng do không hoạt động quá thời gian quy định.",
            )
        except (ConnectionError, OSError) as exc:
            if self._stop_event.is_set():
                reason = "server_shutdown"
            else:
                reason = "socket_error"
                log_event(
                    self.logger,
                    logging.WARNING,
                    LogEvent.SOCKET_ERROR,
                    addr=addr_str,
                    error=type(exc).__name__,
                )
        finally:
            log_event(
                self.logger,
                logging.INFO,
                LogEvent.CLIENT_DISCONNECTED,
                addr=addr_str,
                reason=reason,
            )

    def _send_error_best_effort(
        self,
        client_sock: socket.socket,
        code: int,
        message: str,
    ) -> None:
        """Cố gắng gửi bản tin ERROR cho Client; bỏ qua lỗi nếu socket đã mất kết nối."""
        try:
            send_raw(
                client_sock,
                build_error(code, message),
                max_frame_size=self.config.max_frame_size,
            )
        except (OSError, ValueError):
            pass

    def stop(self, timeout: float = 5.0) -> None:
        """Dừng Server an toàn (idempotent): đóng listening socket, ngắt Client và chờ thread kết thúc."""
        already_stopping = self._stop_event.is_set()
        self._stop_event.set()

        server_sock = self._server_sock
        self._server_sock = None
        if server_sock is not None:
            safe_close_socket(server_sock)

        with self._clients_lock:
            clients_snapshot = list(self._active_clients.values())
            threads_snapshot = list(self._client_threads)

        for client_sock in clients_snapshot:
            self._send_error_best_effort(
                client_sock,
                SERVER_SHUTTING_DOWN,
                "Server đang tắt.",
            )
            safe_close_socket(client_sock)

        current_thread = threading.current_thread()
        if self._accept_thread is not None and self._accept_thread is not current_thread:
            self._accept_thread.join(timeout=timeout)
            self._accept_thread = None

        for thread in threads_snapshot:
            if thread is not current_thread and thread.is_alive():
                thread.join(timeout=timeout)

        if not already_stopping and (server_sock is not None or clients_snapshot):
            log_event(
                self.logger,
                logging.INFO,
                LogEvent.SERVER_STOP,
                closed_clients=len(clients_snapshot),
            )
