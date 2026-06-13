"""
data_prep.py
------------
Lee el archivo de inventario en Excel (varias hojas) y genera una
base de datos SQLite (data/inventario.db) con una sola tabla
'equipos' lista para que el bot de Telegram la consulte.

Cómo funciona:
1. Lee la hoja "INVENTARIO LAPTOPS TOTAL" -> esta es la lista maestra
   con todos los equipos (80 laptops Dell Latitude 3420).
2. Recorre las hojas de cada área (Redes, Robótica, Administrativos,
   Biblioteca, Entregar a Redes) y, para cada placa que encuentra,
   actualiza:
     - 'ubicacion'  -> la ubicación específica donde está esa laptop
     - 'grupo'      -> a qué área/categoría pertenece
3. Guarda todo en SQLite, en la tabla 'equipos'.

Ejecutar con:
    python data_prep.py
"""

import sqlite3
from datetime import datetime
import openpyxl

EXCEL_PATH = "data/inventario_original.xlsx"
DB_PATH = "data/inventario.db"

# Hojas de área -> nombre de "grupo" que le asignamos a cada equipo
SUBSHEETS = {
    "LAPTOPS REDES": "Redes",
    "LAPTOPS ROBOTICA": "Robótica",
    "ADMINISTRATIVOS": "Administrativos",
    "BIBLIOTECA": "Biblioteca",
    "ENTREGAR 25 A REDES": "Redes",
}

# Columnas que queremos extraer de cada hoja (nombre tal como aparece
# en el Excel, sin importar espacios extra)
COLUMNS = [
    "Fecha",
    "# Inscripcion",
    "#",
    "Equipo",
    "Marca",
    "Modelo",
    "Placa",
    "Service Tag (S/N)",
    "Proveniencia",
    "Estado",
    "Ubicación",
    "Observaciones",
]


def find_header_row(ws, key="Placa"):
    """Busca la fila de encabezados (la que contiene la palabra 'Placa')."""
    for i, row in enumerate(ws.iter_rows(min_row=1, max_row=10, values_only=True), start=1):
        if row and any(str(c).strip() == key for c in row if c):
            headers = [str(c).strip() if c is not None else None for c in row]
            return i, headers
    raise ValueError(f"No se encontró la fila de encabezados en la hoja '{ws.title}'")


def col_index(headers, name):
    """Devuelve el índice de una columna por nombre (ignorando espacios)."""
    for i, h in enumerate(headers):
        if h and h == name:
            return i
    return None


def load_master(wb):
    """Carga la hoja maestra 'INVENTARIO LAPTOPS TOTAL' en un diccionario {placa: datos}."""
    ws = wb["INVENTARIO LAPTOPS TOTAL"]
    header_row, headers = find_header_row(ws)
    idx = {name: col_index(headers, name) for name in COLUMNS}

    registros = {}
    for row in ws.iter_rows(min_row=header_row + 1, max_row=ws.max_row, values_only=True):
        placa_raw = row[idx["Placa"]] if idx["Placa"] is not None else None
        if not placa_raw:
            continue
        placa = str(placa_raw).strip()

        fecha = row[idx["Fecha"]] if idx["Fecha"] is not None else None
        if isinstance(fecha, datetime):
            fecha = fecha.strftime("%Y-%m-%d")

        registros[placa] = {
            "numero_inscripcion": row[idx["# Inscripcion"]],
            "numero_inventario": row[idx["#"]],
            "fecha": fecha,
            "equipo": row[idx["Equipo"]],
            "marca": row[idx["Marca"]],
            "modelo": row[idx["Modelo"]],
            "placa": placa,
            "service_tag": row[idx["Service Tag (S/N)"]],
            "procedencia": row[idx["Proveniencia"]],
            "estado": row[idx["Estado"]],
            "ubicacion": row[idx["Ubicación"]],
            "grupo": None,
            "observaciones": row[idx["Observaciones"]],
        }

    return registros


def apply_subsheets(wb, registros):
    """Actualiza 'ubicacion' y 'grupo' usando las hojas de cada área."""
    for sheet_name, grupo in SUBSHEETS.items():
        ws = wb[sheet_name]
        header_row, headers = find_header_row(ws)
        idx = {name: col_index(headers, name) for name in COLUMNS}
        idx_placa = idx["Placa"]
        idx_ubic = idx["Ubicación"]

        for row in ws.iter_rows(min_row=header_row + 1, max_row=ws.max_row, values_only=True):
            placa_raw = row[idx_placa] if idx_placa is not None else None
            if not placa_raw:
                continue
            placa = str(placa_raw).strip()

            if placa not in registros:
                # Placa que está en la hoja de área pero no en la maestra
                # (caso raro). La agregamos con todos los datos que
                # encontremos en esta hoja.
                fecha = row[idx["Fecha"]] if idx["Fecha"] is not None else None
                if isinstance(fecha, datetime):
                    fecha = fecha.strftime("%Y-%m-%d")

                registros[placa] = {
                    "numero_inscripcion": row[idx["# Inscripcion"]] if idx["# Inscripcion"] is not None else None,
                    "numero_inventario": row[idx["#"]] if idx["#"] is not None else None,
                    "fecha": fecha,
                    "equipo": row[idx["Equipo"]] if idx["Equipo"] is not None else "Laptop",
                    "marca": row[idx["Marca"]] if idx["Marca"] is not None else None,
                    "modelo": row[idx["Modelo"]] if idx["Modelo"] is not None else None,
                    "placa": placa,
                    "service_tag": row[idx["Service Tag (S/N)"]] if idx["Service Tag (S/N)"] is not None else None,
                    "procedencia": row[idx["Proveniencia"]] if idx["Proveniencia"] is not None else None,
                    "estado": row[idx["Estado"]] if idx["Estado"] is not None else None,
                    "ubicacion": None,
                    "grupo": None,
                    "observaciones": row[idx["Observaciones"]] if idx["Observaciones"] is not None else None,
                }

            registros[placa]["grupo"] = grupo
            if idx_ubic is not None and row[idx_ubic]:
                registros[placa]["ubicacion"] = str(row[idx_ubic]).strip()

    # A los equipos que no aparecieron en ninguna hoja de área
    # les dejamos un grupo por defecto
    for r in registros.values():
        if r["grupo"] is None:
            r["grupo"] = "Sin asignar"

    return registros


def create_database(registros, db_path=DB_PATH):
    """Crea la base de datos SQLite y la tabla 'equipos'."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS equipos")
    cur.execute(
        """
        CREATE TABLE equipos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_inscripcion TEXT,
            numero_inventario INTEGER,
            fecha TEXT,
            equipo TEXT,
            marca TEXT,
            modelo TEXT,
            placa TEXT UNIQUE,
            service_tag TEXT,
            procedencia TEXT,
            estado TEXT,
            ubicacion TEXT,
            grupo TEXT,
            observaciones TEXT
        )
        """
    )

    for r in registros.values():
        cur.execute(
            """
            INSERT INTO equipos (
                numero_inscripcion, numero_inventario, fecha, equipo, marca,
                modelo, placa, service_tag, procedencia, estado,
                ubicacion, grupo, observaciones
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                r["numero_inscripcion"],
                r["numero_inventario"],
                r["fecha"],
                r["equipo"],
                r["marca"],
                r["modelo"],
                r["placa"],
                r["service_tag"],
                r["procedencia"],
                r["estado"],
                r["ubicacion"],
                r["grupo"],
                r["observaciones"],
            ),
        )

    conn.commit()
    conn.close()


def main():
    print(f"Leyendo {EXCEL_PATH} ...")
    wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)

    registros = load_master(wb)
    print(f"  -> {len(registros)} equipos cargados de 'INVENTARIO LAPTOPS TOTAL'")

    registros = apply_subsheets(wb, registros)
    print("  -> ubicaciones y grupos actualizados con las hojas de área")

    create_database(registros)
    print(f"Listo. Base de datos creada en {DB_PATH} con {len(registros)} equipos.")


if __name__ == "__main__":
    main()
