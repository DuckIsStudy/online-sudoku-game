import unittest

"""
PROTOCOL TESTING
Kiem thu giao thuc TCP va dinh dang du lieu JSON giua Client va Server.

Test cases: PR01 - PR14
So luong: 14 test cases.
"""

class TestProtocol(unittest.TestCase):

    # PR01 - Kiem tra xu ly du lieu khong hop le theo ma hoa UTF-8.
    def test_PR01_invalid_utf8_payload(self):
        self.skipTest("TODO: Chua trien khai")

    # PR02 - Kiem tra xu ly chuoi JSON sai dinh dang.
    def test_PR02_invalid_json_syntax(self):
        self.skipTest("TODO: Chua trien khai")

    # PR03 - Kiem tra xu ly JSON co kieu du lieu khong phai object.
    def test_PR03_json_is_not_object(self):
        self.skipTest("TODO: Chua trien khai")

    # PR04 - Kiem tra xu ly frame co do dai bang 0.
    def test_PR04_frame_length_zero(self):
        self.skipTest("TODO: Chua trien khai")

    # PR05 - Kiem tra xu ly frame co do dai vuot qua gioi han cho phep.
    def test_PR05_frame_exceeds_max_size(self):
        self.skipTest("TODO: Chua trien khai")

    # PR06 - Kiem tra xu ly khi TCP header bi chia thanh nhieu lan gui.
    def test_PR06_tcp_header_fragmentation(self):
        self.skipTest("TODO: Chua trien khai")

    # PR07 - Kiem tra xu ly khi TCP payload bi chia thanh nhieu lan gui.
    def test_PR07_tcp_payload_fragmentation(self):
        self.skipTest("TODO: Chua trien khai")

    # PR08 - Kiem tra xu ly khi nhieu frame duoc gui trong cung mot lan.
    def test_PR08_multiple_frames_in_one_send(self):
        self.skipTest("TODO: Chua trien khai")

    # PR09 - Kiem tra xu ly request bi thieu truong action.
    def test_PR09_missing_action(self):
        self.skipTest("TODO: Chua trien khai")

    # PR10 - Kiem tra xu ly request bi thieu truong payload.
    def test_PR10_missing_payload(self):
        self.skipTest("TODO: Chua trien khai")

    # PR11 - Kiem tra xu ly payload khong co kieu object.
    def test_PR11_payload_is_not_object(self):
        self.skipTest("TODO: Chua trien khai")

    # PR12 - Kiem tra xu ly action khong duoc Server ho tro.
    def test_PR12_unknown_action(self):
        self.skipTest("TODO: Chua trien khai")

    # PR13 - Kiem tra xu ly khi Client gui action chi danh cho Server.
    def test_PR13_client_sends_server_only_action(self):
        self.skipTest("TODO: Chua trien khai")

    # PR14 - Kiem tra gioi han tan suat gui request tu Client.
    def test_PR14_message_rate_limit(self):
        self.skipTest("TODO: Chua trien khai")


if __name__ == "__main__":
    unittest.main()