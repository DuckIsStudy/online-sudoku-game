import random


def hop_le(board, row, col, num):
    for i in range(9):
        if board[row][i] == num or board[i][col] == num:
            return False
    start_row = row - row % 3
    start_col = col - col % 3
    for r in range(start_row, start_row + 3):
        for c in range(start_col, start_col + 3):
            if board[r][c] == num:
                return False
    return True

def dem_loi_giai(board):
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                dem = 0
                for num in range(1, 10):
                    if hop_le(board, r, c, num):
                        board[r][c] = num
                        dem += dem_loi_giai(board)
                        board[r][c] = 0
                        if dem > 1:         
                            break
                return dem
    return 1                                


def dien_bang(board):
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                numbers = list(range(1, 10))
                random.shuffle(numbers)
                for num in numbers:
                    if hop_le(board, r, c, num):
                        board[r][c] = num
                        if dien_bang(board):
                            return True
                        board[r][c] = 0     
                return False
    return True


def tao_de(so_o_trong=45):
    loi_giai = [[0] * 9 for i in range(9)]
    dien_bang(loi_giai)
    de = [row[:] for row in loi_giai]

    cac_o = list(range(81))
    random.shuffle(cac_o)
    for o in cac_o:
        if so_o_trong == 0:
            break
        r, c = o // 9, o % 9
        de[r][c] = 0
        if dem_loi_giai(de) == 1:
            so_o_trong -= 1
        else:
            de[r][c] = loi_giai[r][c]        
    return de, loi_giai


def kiem_tra_nuoc_di(de, loi_giai, row, col, num):
    if row not in range(9) or col not in range(9):
        return False
    if de[row][col] != 0:
        return False
    if loi_giai[row][col] != num:
        return False
    de[row][col] = num
    return True
