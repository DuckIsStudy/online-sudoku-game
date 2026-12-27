import unittest


"""
FUNCTIONAL TESTING
Kiem thu cac chuc nang chinh cua game Sudoku Multiplayer.

Test cases: FT01 - FT16
So luong: 16 test cases.
"""

class TestFunctional(unittest.TestCase):

    # FT01 - Kiem tra tao phong choi moi
    def test_FT01_create_room_success(self):
        self.skipTest("TODO: Chua trien khai")

    # FT02 - Kiem tra tham gia phong bang ma phong hop le.
    def test_FT02_join_room_success(self):
        self.skipTest("TODO: Chua trien khai")

    # FT03 - Kiem tra hai Client cung tham gia mot phong.
    def test_FT03_two_clients_join_same_room(self):
        self.skipTest("TODO: Chua trien khai")

    # FT04 - Kiem tra game tu dong bat dau khi du hai nguoi choi.
    def test_FT04_auto_start_when_room_is_full(self):
        self.skipTest("TODO: Chua trien khai")

    # FT05 - Kiem tra xu ly khi nguoi choi nhap dap an dung.
    def test_FT05_correct_player_move(self):
        self.skipTest("TODO: Chua trien khai")

    # FT06 - Kiem tra xu ly khi nguoi choi nhap dap an sai.
    def test_FT06_incorrect_player_move(self):
        self.skipTest("TODO: Chua trien khai")

    # FT07 - Kiem tra chuc nang xoa gia tri da nhap trong o Sudoku.
    def test_FT07_clear_cell_value(self):
        self.skipTest("TODO: Chua trien khai")

    # FT08 - Kiem tra cap nhat tien do choi cua doi thu.
    def test_FT08_update_opponent_progress(self):
        self.skipTest("TODO: Chua trien khai")

    # FT09 - Kiem tra chuc nang dem thoi gian choi.
    def test_FT09_game_timer_update(self):
        self.skipTest("TODO: Chua trien khai")

    # FT10 - Kiem tra ket qua khi nguoi choi chien thang.
    def test_FT10_game_over_when_player_wins(self):
        self.skipTest("TODO: Chua trien khai")

    # FT11 - Kiem tra ket qua khi nguoi choi thua.
    def test_FT11_game_over_when_player_loses(self):
        self.skipTest("TODO: Chua trien khai")

    # FT12 - Kiem tra ket qua khi tran dau ket thuc hoa.
    def test_FT12_game_over_when_draw(self):
        self.skipTest("TODO: Chua trien khai")

    # FT13 - Kiem tra xu ly khi nguoi choi dau hang.
    def test_FT13_player_forfeit(self):
        self.skipTest("TODO: Chua trien khai")

    # FT14 - Kiem tra xu ly khi hai nguoi choi thao tac dong thoi
    def test_FT14_simultaneous_player_moves(self):
        self.skipTest("TODO: Chua trien khai")

    # FT15 - Kiem tra nguoi choi roi phong va tham gia lai.
    def test_FT15_leave_room_and_rejoin(self):
        self.skipTest("TODO: Chua trien khai")

    # FT16 - Kiem tra xu ly khi ca hai nguoi choi roi phong dong thoi.
    def test_FT16_both_players_leave_simultaneously(self):
        self.skipTest("TODO: Chua trien khai")


if __name__ == "__main__":
    unittest.main()