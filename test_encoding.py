# test_encoding.py — chạy: python test_encoding.py
import pyodbc

conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost,1433;"
    "DATABASE=eyewear_shop;"
    "UID=sa;PWD=Toan0707;"
    "TrustServerCertificate=yes;"
)

conn = pyodbc.connect(conn_str)
conn.setdecoding(pyodbc.SQL_CHAR, encoding='utf-8')
conn.setdecoding(pyodbc.SQL_WCHAR, encoding='utf-16le')

cursor = conn.cursor()

test_name = "Nguyễn Văn Test Raw"
print("Chuỗi Python gốc:", test_name)
print("Repr:", repr(test_name))

cursor.execute("SELECT ? AS test_col", test_name)
row = cursor.fetchone()
print("Kết quả SELECT lại ngay lập tức:", row.test_col)

conn.close()