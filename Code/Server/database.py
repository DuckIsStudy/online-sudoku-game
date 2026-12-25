import os
import mysql.connector


HOST = os.getenv("DB_HOST", "localhost")
PORT = int(os.getenv("DB_PORT", "3306"))
USER = os.getenv("DB_USER", "root")
PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "sudoku_db")


def ket_noi():
    """Mở kết nối tới database sudoku_db và trả về kết nối đó."""
    conn = mysql.connector.connect(
        host=HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=DB_NAME,
    )
    return conn


def tao_bang(duong_dan="Extra/db_scripts/init_db.sql"):
    """Đọc file init_db.sql và chạy từng câu lệnh để tạo bảng."""

    f = open(duong_dan, "r", encoding="utf-8")
    noi_dung = f.read()
    f.close()


    cac_dong = []
    for dong in noi_dung.split("\n"):
        if not dong.strip().startswith("--"):
            cac_dong.append(dong)
    noi_dung = "\n".join(cac_dong)

    cac_cau_lenh = noi_dung.split(";")

  
    conn = mysql.connector.connect(
        host=HOST, port=PORT, user=USER, password=PASSWORD
    )
    cursor = conn.cursor()

 
    for cau_lenh in cac_cau_lenh:
        if cau_lenh.strip() != "":
            cursor.execute(cau_lenh)

    conn.commit()
    cursor.close()
    conn.close()
    print("Đã tạo xong các bảng!")


def xem_cac_bang():
    """In ra tên các bảng hiện có để kiểm tra."""
    conn = ket_noi()
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    for dong in cursor.fetchall():
        print("-", dong[0])
    cursor.close()
    conn.close()



if __name__ == "__main__":
    tao_bang()
    xem_cac_bang()