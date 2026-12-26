import unittest

"""
VALIDATION AND DISCONNECT TESTING
Kiem thu tinh hop le cua du lieu dau vao va xu ly ngat ket noi Socket.

Validation: VA01 - VA17 (17 test cases).
Disconnect: SK01 - SK12 (12 test cases).
Tong so: 29 test cases.
"""

class TestInvalidData(unittest.TestCase):
    """VA01 - VA17: Kiểm tra dữ liệu không hợp lệ."""

    # VA01 - Kiem tra CREATE_ROOM khi thieu nickname.
    def test_VA01_missing_nickname(self):
        self.skipTest("TODO: Chua trien khai")

    # VA02 - Kiem tra nickname rong hoac chi chua khoang trang.
    def test_VA02_empty_nickname(self):
        self.skipTest("TODO: Chua trien khai")

    # VA03 - Kiem tra nickname vuot qua 20 ky tu.
    def test_VA03_nickname_too_long(self):
        self.skipTest("TODO: Chua trien khai")

    # VA04 - Kiem tra nickname chua ky tu dieu khien khong hop le.
    def test_VA04_nickname_control_characters(self):
        self.skipTest("TODO: Chua trien khai")

    # VA05 - Kiem tra ma phong khong dung dinh dang.
    def test_VA05_invalid_room_code(self):
        self.skipTest("TODO: Chua trien khai")

    # VA06 - Kiem tra chuc nang chuyen ma phong chu thuong thanh chu hoa.
    def test_VA06_lowercase_room_code(self):
        self.skipTest("TODO: Chua trien khai")

    # VA07 - Kiem tra JOIN_ROOM khi thieu room_code.
    def test_VA07_missing_room_code(self):
        self.skipTest("TODO: Chua trien khai")

    # VA08 - Kiem tra JOIN_ROOM khi thieu nickname.
    def test_VA08_missing_join_nickname(self):
        self.skipTest("TODO: Chua trien khai")

    # VA09 - Kiem tra PLAYER_MOVE khi thieu row, col hoac value.
    def test_VA09_missing_move_fields(self):
        self.skipTest("TODO: Chua trien khai")

    # VA10 - Kiem tra row va col co kieu du lieu khong hop le.
    def test_VA10_invalid_row_col_type(self):
        self.skipTest("TODO: Chua trien khai")

    # VA11 - Kiem tra value co kieu du lieu khong hop le.
    def test_VA11_invalid_value_type(self):
        self.skipTest("TODO: Chua trien khai")

    # VA12 - Kiem tra row va col nho hon gia tri cho phep.
    def test_VA12_row_col_below_range(self):
        self.skipTest("TODO: Chua trien khai")

    # VA13 - Kiem tra row va col lon hon gia tri cho phep.
    def test_VA13_row_col_above_range(self):
        self.skipTest("TODO: Chua trien khai")

    # VA14 - Kiem tra value nho hon gia tri cho phep.
    def test_VA14_value_below_range(self):
        self.skipTest("TODO: Chua trien khai")

    # VA15 - Kiem tra value lon hon gia tri cho phep.
    def test_VA15_value_above_range(self):
        self.skipTest("TODO: Chua trien khai")

    # VA16 - Kiem tra timestamp cua PING co kieu du lieu khong hop le.
    def test_VA16_invalid_ping_timestamp(self):
        self.skipTest("TODO: Chua trien khai")

    # VA17 - Kiem tra FORFEIT khi thieu room_code.
    def test_VA17_forfeit_missing_room_code(self):  
        self.skipTest("TODO: Chua trien khai")




class TestDisconnect(unittest.TestCase):
    """SK01 - SK12: Kiểm tra Socket và ngắt kết nối."""

    # SK01 - Kiem tra xu ly khi Client dong ket noi binh thuong (EOF).
    def test_SK01_normal_eof(self):
        self.skipTest("TODO: Chua trien khai")

    # SK02 - Kiem tra xu ly khi Client ngat ket noi dot ngot.
    def test_SK02_unexpected_disconnect(self):
        self.skipTest("TODO: Chua trien khai")

    # SK03 - Kiem tra xu ly khi Client khong hoat dong qua thoi gian cho phep.
    def test_SK03_idle_timeout(self):
        self.skipTest("TODO: Chua trien khai")

    # SK04 - Kiem tra co che heartbeat PING/PONG giua Client va Server.
    def test_SK04_ping_pong_heartbeat(self):
        self.skipTest("TODO: Chua trien khai")

    # SK05 - Kiem tra Server dong ket noi Client khi nhan frame khong hop le.
    def test_SK05_invalid_frame_closes_client(self):
        self.skipTest("TODO: Chua trien khai")

    # SK06 - Kiem tra loi noi bo cua mot Client khong anh huong Client khac.
    def test_SK06_internal_exception_isolated(self):
        self.skipTest("TODO: Chua trien khai")

    # SK07 - Kiem tra ham cleanup co the duoc goi nhieu lan an toan.
    def test_SK07_cleanup_idempotent(self):
        self.skipTest("TODO: Chua trien khai")

    # SK08 - Kiem tra xu ly khi Server tat.
    def test_SK08_server_shutdown(self):
        self.skipTest("TODO: Chua trien khai")

    # SK09 - Kiem tra xu ly khi gui ERROR den Socket da dong.
    def test_SK09_send_error_after_socket_dead(self):
        self.skipTest("TODO: Chua trien khai")

    # SK10 - Kiem tra loi cua mot Client khong lam dung Server.
    def test_SK10_client_error_does_not_stop_server(self):
        self.skipTest("TODO: Chua trien khai")

    # SK11 - Kiem tra xu ly khi Client ngat ket noi trong luc Server dang gui du lieu.
    def test_SK11_disconnect_while_server_sending(self):
        self.skipTest("TODO: Chua trien khai")

    # SK12 - Kiem tra Client co the ket noi lai sau khi bi ngat ket noi.
    def test_SK12_reconnect_after_disconnect(self):
        self.skipTest("TODO: Chua trien khai")


if __name__ == "__main__":
    unittest.main()
