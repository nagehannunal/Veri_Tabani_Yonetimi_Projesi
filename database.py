
import pyodbc

def baglanti():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=DESKTOP-74H0UGF;"
        "DATABASE=RestoranOtomasyonDB;"
        "Trusted_Connection=yes;"
    )


def oku(sql, *parametreler):
    conn = baglanti()

    try:
        return conn.cursor().execute(
            sql, *parametreler
        ).fetchall()
    finally:
        conn.close()


def yaz(sql, *parametreler):
    conn = baglanti()

    try:
        conn.cursor().execute(sql, *parametreler)
        conn.commit()
    finally:
        conn.close()
