import unittest

"""
STRESS AND PERFORMANCE TESTING
Kiem thu kha nang chiu tai va hieu nang cua Server khi co nhieu Client hoat dong.

Test cases: SP01 - SP11
So luong: 11 test cases.
"""

class TestStress(unittest.TestCase):

    # SP01 - Kiem tra Server khi hoat dong voi tai thap.
    def test_SP01_low_load_multiple_clients(self):
        self.skipTest("TODO: Chua trien khai")

    # SP02 - Kiem tra Server khi hoat dong voi tai cao.
    def test_SP02_high_load_multiple_clients(self):
        self.skipTest("TODO: Chua trien khai")

    # SP03 - Kiem tra thoi gian phan hoi cua Server.
    def test_SP03_measure_response_time(self):
        self.skipTest("TODO: Chua trien khai")

    # SP04 - Kiem tra thong luong xu ly request cua Server.
    def test_SP04_measure_throughput(self):
        self.skipTest("TODO: Chua trien khai")

    # SP05 - Kiem tra ty le loi khi Server chiu tai.
    def test_SP05_measure_error_rate(self):
        self.skipTest("TODO: Chua trien khai")

    # SP06 - Kiem tra muc su dung CPU va RAM khi Server chiu tai.
    def test_SP06_monitor_cpu_and_memory(self):
        self.skipTest("TODO: Chua trien khai")

    # SP07 - Kiem tra kha nang phuc hoi cua Server sau khi giam tai.
    def test_SP07_server_recovery_after_load(self):
        self.skipTest("TODO: Chua trien khai")

    # SP08 - Kiem tra kha nang tang dan so luong Client ket noi.
    def test_SP08_gradually_increase_client_load(self):
        self.skipTest("TODO: Chua trien khai")

    # SP09 - Kiem tra Server khi phai xu ly request lien tuc trong thoi gian dai.
    def test_SP09_sustained_load_over_time(self):
        self.skipTest("TODO: Chua trien khai")

    # SP10 - Kiem tra nhieu Client tao va tham gia phong dong thoi.
    def test_SP10_concurrent_room_creation_and_joining(self):
        self.skipTest("TODO: Chua trien khai")
    
    # SP11 - Kiem tra muc su dung CPU va RAM sau khi cac Client ngat ket noi.
    def test_SP11_resource_usage_after_all_clients_disconnect(self):
        self.skipTest("TODO: Chua trien khai")


if __name__ == "__main__":
    unittest.main()