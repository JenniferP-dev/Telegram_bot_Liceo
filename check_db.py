import sqlite3

conn = sqlite3.connect("data/inventario.db")
cur = conn.cursor()

total = cur.execute("SELECT COUNT(*) FROM equipos").fetchone()
print("Total de equipos:", total)

placas = cur.execute("SELECT placa FROM equipos LIMIT 5").fetchall()
print("Ejemplos de placas:", placas)

conn.close()