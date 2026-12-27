"""Kiểm thử cấu hình Client, TCP NetworkClient (đồng bộ & luồng nền) và AppWindow."""

import json
from pathlib import Path
import socket
import struct
import tempfile
import threading
import time
import tkinter as tk
import unittest

from Code.Client.config import ClientConfig, load_config
from Code.Client.network_client import (
    ConnectionState,
    ConnectionTimeoutError,
    FrameError,
    HEADER_FORMAT,
    NetworkClient,
    NetworkClientError,
)
from Code.Client.ui.app_window import AppWindow


def _pack_frame(payload: dict) -> bytes:
    body = json.dumps(payload).encode("utf-8")
    return struct.pack(HEADER_FORMAT, len(body)) + body


class TestClientConfig(unittest.TestCase):
    def test_load_default_config_when_env_missing(self):
        missing_env = Path(tempfile.gettempdir()) / "nonexistent_sudoku_client.env"
        cfg = load_config(env_path=missing_env)
        self.assertEqual(cfg.server_host, "127.0.0.1")
        self.assertEqual(cfg.server_port, 5050)
        self.assertEqual(cfg.connect_timeout, 5.0)
        self.assertEqual(cfg.socket_timeout, 30.0)
        self.assertEqual(cfg.heartbeat_interval, 15.0)
        self.assertEqual(cfg.max_frame_size, 65536)

    def test_load_config_from_env_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(
                "SERVER_HOST=192.168.1.50\n"
                "SERVER_PORT=6000\n"
                "CONNECT_TIMEOUT=2.5\n"
                "SOCKET_TIMEOUT=10.0\n"
                "HEARTBEAT_INTERVAL=12.0\n"
                "MAX_FRAME_SIZE=32768\n",
                encoding="utf-8",
            )
            cfg = load_config(env_path=env_file)
            self.assertEqual(cfg.server_host, "192.168.1.50")
            self.assertEqual(cfg.server_port, 6000)
            self.assertEqual(cfg.connect_timeout, 2.5)
            self.assertEqual(cfg.socket_timeout, 10.0)
            self.assertEqual(cfg.heartbeat_interval, 12.0)
            self.assertEqual(cfg.max_frame_size, 32768)

    def test_invalid_config_raises_value_error(self):
        with self.assertRaises(ValueError):
            ClientConfig(server_port=70000).validate()
        with self.assertRaises(ValueError):
            ClientConfig(connect_timeout=0).validate()
        with self.assertRaises(ValueError):
            ClientConfig(server_host="   ").validate()


class TestNetworkClient(unittest.TestCase):
    def test_connect_send_recv_ping_and_disconnect(self):
        received_from_client = []
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]

        def server_worker():
            conn, _ = server_sock.accept()
            with conn:
                for _ in range(2):
                    hdr = conn.recv(4)
                    (length,) = struct.unpack(HEADER_FORMAT, hdr)
                    body = b""
                    while len(body) < length:
                        body += conn.recv(length - len(body))
                    received_from_client.append(json.loads(body.decode("utf-8")))

                reply = _pack_frame(
                    {"action": "ROOM_CREATED", "payload": {"room_code": "A7K2P9", "status": "WAITING"}}
                )
                for i in range(0, len(reply), 3):
                    conn.sendall(reply[i : i + 3])
                    time.sleep(0.01)

        thread = threading.Thread(target=server_worker, daemon=True)
        thread.start()

        states = []
        cfg = ClientConfig(server_host="127.0.0.1", server_port=port, connect_timeout=2.0, socket_timeout=2.0)
        client = NetworkClient(config=cfg, on_state_change=lambda st, _: states.append(st))

        try:
            client.connect()
            self.assertTrue(client.is_connected)
            client.send_message("CREATE_ROOM", {"nickname": "Long"})
            client.ping()

            msg = client.recv_message()
            self.assertEqual(msg["action"], "ROOM_CREATED")
            self.assertEqual(msg["payload"]["room_code"], "A7K2P9")

            eof_msg = client.recv_message()
            self.assertIsNone(eof_msg)
            self.assertFalse(client.is_connected)
            self.assertEqual(client.state, ConnectionState.DISCONNECTED)
        finally:
            client.disconnect()
            server_sock.close()
            thread.join(timeout=2.0)

        self.assertEqual(received_from_client[0]["action"], "CREATE_ROOM")
        self.assertEqual(received_from_client[0]["payload"]["nickname"], "Long")
        self.assertEqual(received_from_client[1]["action"], "PING")
        self.assertIn(ConnectionState.CONNECTING, states)
        self.assertIn(ConnectionState.CONNECTED, states)
        self.assertIn(ConnectionState.DISCONNECTED, states)

    def test_connect_refused_sets_error_state(self):
        temp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        temp_sock.bind(("127.0.0.1", 0))
        unused_port = temp_sock.getsockname()[1]
        temp_sock.close()

        cfg = ClientConfig(server_host="127.0.0.1", server_port=unused_port, connect_timeout=1.0)
        client = NetworkClient(config=cfg)
        with self.assertRaises(NetworkClientError):
            client.connect()
        self.assertEqual(client.state, ConnectionState.ERROR)
        self.assertFalse(client.is_connected)
        self.assertNotEqual(client.last_error, "")

    def test_recv_timeout_when_server_silent(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]
        hold_event = threading.Event()

        def silent_server():
            conn, _ = server_sock.accept()
            with conn:
                hold_event.wait(timeout=2.0)

        t = threading.Thread(target=silent_server, daemon=True)
        t.start()

        cfg = ClientConfig(server_host="127.0.0.1", server_port=port, connect_timeout=1.0, socket_timeout=0.2)
        with NetworkClient(config=cfg) as client:
            with self.assertRaises(ConnectionTimeoutError):
                client.recv_message()
            self.assertTrue(client.is_connected)

        hold_event.set()
        server_sock.close()
        t.join(timeout=2.0)

    def test_partial_frame_eof_raises_frame_error(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]

        def truncated_server():
            conn, _ = server_sock.accept()
            with conn:
                conn.sendall(struct.pack(HEADER_FORMAT, 50) + b"hello")

        t = threading.Thread(target=truncated_server, daemon=True)
        t.start()

        cfg = ClientConfig(server_host="127.0.0.1", server_port=port, connect_timeout=1.0, socket_timeout=1.0)
        client = NetworkClient(config=cfg)
        try:
            client.connect()
            with self.assertRaises(FrameError):
                client.recv_message()
            self.assertEqual(client.state, ConnectionState.ERROR)
        finally:
            client.disconnect()
            server_sock.close()
            t.join(timeout=2.0)

    def test_oversized_frame_rejected(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]

        def oversized_server():
            conn, _ = server_sock.accept()
            with conn:
                conn.sendall(struct.pack(HEADER_FORMAT, 999999))

        t = threading.Thread(target=oversized_server, daemon=True)
        t.start()

        cfg = ClientConfig(
            server_host="127.0.0.1",
            server_port=port,
            connect_timeout=1.0,
            socket_timeout=1.0,
            max_frame_size=1024,
        )
        client = NetworkClient(config=cfg)
        try:
            client.connect()
            with self.assertRaises(FrameError):
                client.recv_message()
            self.assertEqual(client.state, ConnectionState.ERROR)
        finally:
            client.disconnect()
            server_sock.close()
            t.join(timeout=2.0)

    def test_background_receive_thread_and_event_queue(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]

        def server_worker():
            conn, _ = server_sock.accept()
            with conn:
                conn.sendall(_pack_frame({"action": "LOBBY_UPDATE", "payload": {"players": ["Long"]}}))
                time.sleep(0.05)
                conn.sendall(_pack_frame({"action": "PONG", "payload": {"ok": True}}))
                time.sleep(0.05)

        t = threading.Thread(target=server_worker, daemon=True)
        t.start()

        cfg = ClientConfig(server_host="127.0.0.1", server_port=port, connect_timeout=1.0, socket_timeout=0.3)
        client = NetworkClient(config=cfg)
        try:
            client.connect()
            client.start_receiving(enable_heartbeat=False)
            self.assertTrue(client.is_receiving)

            deadline = time.time() + 2.0
            collected = []
            while time.time() < deadline:
                collected.extend(client.drain_events())
                if any(ev.get("type") == "disconnected" for ev in collected):
                    break
                time.sleep(0.02)

            messages = [ev["data"]["action"] for ev in collected if ev.get("type") == "message"]
            self.assertEqual(messages, ["LOBBY_UPDATE", "PONG"])
            self.assertTrue(any(ev.get("type") == "disconnected" for ev in collected))
        finally:
            client.disconnect()
            server_sock.close()
            t.join(timeout=2.0)


class TestAppWindow(unittest.TestCase):
    def test_app_window_status_and_navigation(self):
        try:
            app = AppWindow(config=ClientConfig())
        except tk.TclError as exc:
            self.skipTest(f"Môi trường không có màn hình GUI (headless): {exc}")
            return

        try:
            self.assertIn("home", app.frames)
            self.assertIn("lobby", app.frames)
            self.assertIn("game", app.frames)
            self.assertIn("result", app.frames)

            app.set_status("Đang xử lý yêu cầu...", "pending")
            self.assertIn("Đang xử lý", app.status_badge.cget("text"))

            app.show_frame("lobby")
            app.show_frame("home")
        finally:
            app.on_close()


if __name__ == "__main__":
    unittest.main()
