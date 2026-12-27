import unittest

"""
ROOM AND GAME STATE TESTING
Kiem thu quan ly phong choi va trang thai cua tran dau.

Test cases: RM01 - RM11
So luong: 11 test cases.
"""

class TestRoom(unittest.TestCase):

    # RM01 - Kiem tra tham gia phong khong ton tai.
    def test_RM01_join_nonexistent_room(self):
        self.skipTest("TODO: Chua trien khai")

    # RM02 - Kiem tra tham gia phong da du so luong nguoi choi.
    def test_RM02_join_full_room(self):
        self.skipTest("TODO: Chua trien khai")

    # RM03 - Kiem tra tao phong khi Client da o trong mot phong khac.
    def test_RM03_create_room_while_already_in_room(self):
        self.skipTest("TODO: Chua trien khai")

    # RM04 - Kiem tra tham gia phong khac khi Client da o trong mot phong.
    def test_RM04_join_another_room_while_already_in_room(self):
        self.skipTest("TODO: Chua trien khai")

    # RM05 - Kiem tra PLAYER_MOVE khi Client chua tham gia phong.
    def test_RM05_player_move_without_room(self):
        self.skipTest("TODO: Chua trien khai")

    # RM06 - Kiem tra FORFEIT khi Client chua tham gia phong.
    def test_RM06_forfeit_without_room(self):
        self.skipTest("TODO: Chua trien khai")

    # RM07 - Kiem tra gui nuoc di khi game chua bat dau.
    def test_RM07_player_move_before_game_starts(self):
        self.skipTest("TODO: Chua trien khai")

    # RM08 - Kiem tra gui nuoc di khi game da ket thuc.
    def test_RM08_player_move_after_game_ends(self):
        self.skipTest("TODO: Chua trien khai")

    # RM09 - Kiem tra khong cho phep thay doi o Sudoku co dinh.
    def test_RM09_modify_fixed_sudoku_cell(self):
        self.skipTest("TODO: Chua trien khai")

    # RM10 - Kiem tra nhieu Client tao phong dong thoi.
    def test_RM10_multiple_clients_create_rooms_simultaneously(self):
        self.skipTest("TODO: Chua trien khai")

    # RM11 - Kiem tra hai Client dong thoi tham gia vao mot cho trong cuoi cung.    
    def test_RM11_two_clients_compete_for_last_room_slot(self):
        self.skipTest("TODO: Chua trien khai")


if __name__ == "__main__":
    unittest.main()