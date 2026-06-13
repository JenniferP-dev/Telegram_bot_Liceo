import sqlite3

DB_PATH = "data/inventario.db"

def buscar_por_placa(placa):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT * FROM equipos WHERE placa = ?", (placa,))
    row = cur.fetchone()
    columns = [d[0] for d in cur.description]
    conn.close()

    if row is None:
        return None
    return dict(zip(columns, row))
    
def equipos_por_grupo(grupo):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT placa, modelo, ubicacion FROM equipos WHERE grupo = ? ORDER BY ubicacion", (grupo,))
    rows = cur.fetchall()
    conn.close()
    return rows

def resumen_general():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    total = cur.execute("SELECT COUNT(*) FROM equipos").fetchone()[0]

    por_grupo = cur.execute("SELECT grupo, COUNT(*) FROM equipos GROUP BY grupo ORDER BY COUNT(*) DESC").fetchall()
    
    por_marca = cur.execute("SELECT COALESCE(marca, 'Sin marca'), COUNT(*) FROM equipos GROUP BY marca ORDER BY COUNT(*) DESC").fetchall()

    por_estado = cur.execute("SELECT COALESCE(estado, 'Sin marca'), COUNT(*) FROM equipos GROUP BY estado ORDER BY COUNT(*) DESC").fetchall()

    conn.close()
    return {
        "total": total,
        "por_grupo": por_grupo,
        "por_marca": por_marca,
        "por_estado": por_estado,
    }
