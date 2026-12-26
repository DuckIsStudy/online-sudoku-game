"""Test client_handler.py bằng socket thật (socketpair), bám theo các Test Case PR*/SK* của nhóm.

Chạy:  python -m unittest Code/Server/tests/test_client_handler.py -v
"""
import json
import logging
import socket
import struct
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from client_handler import MAX_FRAME_SIZE, ClientHandler, ErrorCode, ProtocolError  # noqa: E402

logging.getLogger("sudoku").addHandler(logging.NullHandler())  # tắt log ồn khi chạy test


def frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def jframe(obj) -> bytes:
    return frame(json.dumps(obj).encode("utf-8"))


def recv_exact(sock, n):
    data = b""
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            return None
        data += chunk
    return data


def read_msg(sock):
    """Đọc một bản tin Server gửi; None nếu Server đã đóng kết nối."""
    header = recv_exact(sock, 4)
    if header is None:
        return None
    (length,) = struct.unpack(">I", header)
    return json.loads(recv_exact(sock, length).decode("utf-8"))


class HandlerCase(unittest.TestCase):
    def start(self, **kwargs):
        server_sock, client_sock = socket.socketpair()
        client_sock.settimeout(3)
        handler = ClientHandler(server_sock, ("127.0.0.1", 50000), **kwargs)
        handler.start()
        self.addCleanup(self._close, handler, client_sock)
        return handler, client_sock

    @staticmethod
    def _close(handler, client_sock):
        client_sock.close()
        handler.join(timeout=3)

    def assert_error(self, sock, code):
        msg = read_msg(sock)
        self.assertEqual(msg["action"], "ERROR")
        self.assertEqual(msg["payload"]["code"], int(code))
        self.assertEqual(msg["payload"]["name"], code.name)

    def assert_alive(self, sock):
        sock.sendall(jframe({"action": "PING", "payload": {"timestamp": 1}}))
        self.assertEqual(read_msg(sock)["action"], "PONG")


class TestProtocol(HandlerCase):
    def test_ping_pong(self):  # SK04
        _, c = self.start()
        c.sendall(jframe({"action": "PING", "payload": {"timestamp": 12.5}}))
        msg = read_msg(c)
        self.assertEqual(msg["action"], "PONG")
        self.assertEqual(msg["payload"]["timestamp"], 12.5)
        self.assertIn("server_time", msg["payload"])

    def test_ping_timestamp_errors(self):
        _, c = self.start()
        c.sendall(jframe({"action": "PING", "payload": {}}))
        self.assert_error(c, ErrorCode.MISSING_FIELD)
        c.sendall(jframe({"action": "PING", "payload": {"timestamp": True}}))
        self.assert_error(c, ErrorCode.INVALID_FIELD_TYPE)
        c.sendall(jframe({"action": "PING", "payload": {"timestamp": "abc"}}))
        self.assert_error(c, ErrorCode.INVALID_FIELD_TYPE)
        self.assert_alive(c)

    def test_invalid_utf8(self):  # PR01
        _, c = self.start()
        c.sendall(frame(b"\xff\xfe\xfa"))
        self.assert_error(c, ErrorCode.INVALID_ENCODING)
        self.assert_alive(c)

    def test_invalid_json_keeps_connection(self):  # PR02
        _, c = self.start()
        c.sendall(frame(b'{"action": "PING", '))
        self.assert_error(c, ErrorCode.INVALID_JSON)
        self.assert_alive(c)

    def test_json_not_object(self):  # PR03
        _, c = self.start()
        for body in (b"[1,2]", b'"abc"', b"42", b"null"):
            c.sendall(frame(body))
            self.assert_error(c, ErrorCode.INVALID_JSON)
        self.assert_alive(c)

    def test_missing_action_and_payload(self):  # PR09, PR10
        _, c = self.start()
        c.sendall(jframe({"payload": {}}))
        self.assert_error(c, ErrorCode.MISSING_FIELD)
        c.sendall(jframe({"action": "PING"}))
        self.assert_error(c, ErrorCode.MISSING_FIELD)
        self.assert_alive(c)

    def test_payload_not_object(self):  # PR11
        _, c = self.start()
        for bad in ([1], "x", 5, None):
            c.sendall(jframe({"action": "PING", "payload": bad}))
            self.assert_error(c, ErrorCode.INVALID_FIELD_TYPE)
        self.assert_alive(c)

    def test_action_not_string(self):
        _, c = self.start()
        c.sendall(jframe({"action": 5, "payload": {}}))
        self.assert_error(c, ErrorCode.INVALID_FIELD_TYPE)

    def test_unknown_and_server_only_action(self):  # PR12, PR13
        _, c = self.start()
        for action in ("HACK", "GAME_START", "ROOM_CREATED"):
            c.sendall(jframe({"action": action, "payload": {}}))
            self.assert_error(c, ErrorCode.UNKNOWN_ACTION)
        self.assert_alive(c)

    def test_zero_length_frame_closes(self):  # PR04
        h, c = self.start()
        c.sendall(struct.pack(">I", 0))
        self.assert_error(c, ErrorCode.INVALID_FRAME_LENGTH)
        self.assertIsNone(read_msg(c))
        h.join(timeout=3)
        self.assertFalse(h.is_alive())

    def test_oversize_frame_closes(self):  # PR05
        h, c = self.start()
        c.sendall(struct.pack(">I", MAX_FRAME_SIZE + 1))
        self.assert_error(c, ErrorCode.INVALID_FRAME_LENGTH)
        self.assertIsNone(read_msg(c))

    def test_split_header_and_payload(self):  # PR06, PR07
        _, c = self.start()
        data = jframe({"action": "PING", "payload": {"timestamp": 7}})
        for i in range(len(data)):
            c.sendall(data[i:i + 1])
        self.assertEqual(read_msg(c)["payload"]["timestamp"], 7)

    def test_multiple_frames_in_one_send(self):  # PR08
        _, c = self.start()
        c.sendall(b"".join(jframe({"action": "PING", "payload": {"timestamp": i}}) for i in range(5)))
        self.assertEqual([read_msg(c)["payload"]["timestamp"] for _ in range(5)], [0, 1, 2, 3, 4])


class TestDispatchAndLifecycle(HandlerCase):
    def test_dispatcher_receives_action(self):
        got = []
        done = threading.Event()

        def dispatcher(handler, action, payload):
            got.append((action, payload))
            handler.send_message("ROOM_CREATED", {"room_code": "A7K2P9"})
            done.set()

        _, c = self.start(dispatcher=dispatcher)
        c.sendall(jframe({"action": "CREATE_ROOM", "payload": {"nickname": "An"}}))
        self.assertEqual(read_msg(c)["payload"]["room_code"], "A7K2P9")
        self.assertTrue(done.wait(2))
        self.assertEqual(got, [("CREATE_ROOM", {"nickname": "An"})])

    def test_dispatcher_protocol_error_keeps_connection(self):
        def dispatcher(handler, action, payload):
            raise ProtocolError(ErrorCode.ROOM_NOT_FOUND)

        _, c = self.start(dispatcher=dispatcher)
        c.sendall(jframe({"action": "JOIN_ROOM", "payload": {}}))
        self.assert_error(c, ErrorCode.ROOM_NOT_FOUND)
        self.assert_alive(c)

    def test_no_dispatcher_replies_not_implemented(self):
        _, c = self.start()
        c.sendall(jframe({"action": "CREATE_ROOM", "payload": {}}))
        self.assert_error(c, ErrorCode.INTERNAL_ERROR)
        self.assert_alive(c)

    def test_internal_exception_closes_only_that_client(self):  # SK06, SK10
        def dispatcher(handler, action, payload):
            raise RuntimeError("boom")

        h, c = self.start(dispatcher=dispatcher)
        _, other = self.start()
        c.sendall(jframe({"action": "FORFEIT", "payload": {}}))
        self.assert_error(c, ErrorCode.INTERNAL_ERROR)
        self.assertIsNone(read_msg(c))
        h.join(timeout=3)
        self.assertFalse(h.is_alive())
        self.assert_alive(other)

    def test_bad_frame_closes_only_that_client(self):  # SK05
        _, a = self.start()
        _, b = self.start()
        a.sendall(struct.pack(">I", 0))
        self.assert_error(a, ErrorCode.INVALID_FRAME_LENGTH)
        self.assertIsNone(read_msg(a))
        self.assert_alive(b)

    def test_client_eof_runs_cleanup_once(self):  # SK01
        calls = []
        h, c = self.start(on_close=calls.append)
        self.assert_alive(c)
        c.close()
        h.join(timeout=3)
        self.assertFalse(h.is_alive())
        self.assertEqual(calls, [h])

    def test_abrupt_disconnect_mid_frame(self):  # SK02
        calls = []
        h, c = self.start(on_close=calls.append)
        c.sendall(struct.pack(">I", 50) + b"abc")  # hứa 50 byte nhưng chỉ gửi 3 rồi tắt
        c.close()
        h.join(timeout=3)
        self.assertFalse(h.is_alive())
        self.assertEqual(len(calls), 1)

    def test_idle_timeout(self):  # SK03
        calls = []
        h, c = self.start(idle_timeout=0.3, on_close=calls.append)
        self.assert_error(c, ErrorCode.IDLE_TIMEOUT)
        self.assertIsNone(read_msg(c))
        h.join(timeout=3)
        self.assertEqual(len(calls), 1)

    def test_ping_keeps_connection_alive(self):  # SK04
        _, c = self.start(idle_timeout=0.5)
        for _ in range(4):
            self.assert_alive(c)
            threading.Event().wait(0.25)
        self.assert_alive(c)

    def test_cleanup_is_idempotent(self):  # SK07
        calls = []
        h, c = self.start(on_close=calls.append)
        h.cleanup()
        h.cleanup()
        h.join(timeout=3)
        self.assertEqual(len(calls), 1)

    def test_send_error_on_dead_socket_does_not_raise(self):  # SK09
        h, c = self.start()
        h.cleanup()
        h.send_error(ErrorCode.INTERNAL_ERROR, best_effort=True)
        with self.assertRaises(OSError):
            h.send_error(ErrorCode.INTERNAL_ERROR, best_effort=False)

    def test_stop_notifies_client(self):  # SK08
        calls = []
        h, c = self.start(on_close=calls.append)
        self.assert_alive(c)
        h.stop()
        self.assert_error(c, ErrorCode.SERVER_SHUTTING_DOWN)
        h.join(timeout=3)
        self.assertFalse(h.is_alive())
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
