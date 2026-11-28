"""
Crea una base de datos de ejemplo (con datos INVENTADOS) con la misma estructura
que usa el sistema de ventas, para poder probar el análisis sin mostrar datos reales.

Uso:
    python crear_datos_ejemplo.py            # crea ejemplo/mateverso-ejemplo.db
    python analizar_ventas.py --db ejemplo/mateverso-ejemplo.db --salida ejemplo/dashboard-ejemplo.html
"""
import os
import random
import sqlite3
from datetime import date, timedelta

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ejemplo")
RUTA = os.path.join(CARPETA, "mateverso-ejemplo.db")

ESQUEMA = """
CREATE TABLE productos (
    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, costo INTEGER NOT NULL, precio INTEGER NOT NULL
);
CREATE TABLE ventas (
    numero INTEGER PRIMARY KEY, fecha TEXT NOT NULL, fecha_segundo_pago TEXT,
    productos TEXT NOT NULL, costo_total INTEGER NOT NULL,
    bolsa INTEGER NOT NULL DEFAULT 0, sticker INTEGER NOT NULL DEFAULT 0, tarjeta INTEGER NOT NULL DEFAULT 0,
    precio_venta INTEGER NOT NULL, medio TEXT NOT NULL, estado TEXT NOT NULL,
    es_regalo INTEGER NOT NULL DEFAULT 0, nota TEXT NOT NULL DEFAULT ''
);
CREATE TABLE items_venta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    venta_numero INTEGER NOT NULL REFERENCES ventas(numero) ON DELETE CASCADE,
    posicion INTEGER NOT NULL, nombre TEXT NOT NULL, cantidad INTEGER NOT NULL,
    costo_unitario INTEGER NOT NULL, precio_unitario INTEGER NOT NULL
);
"""

# (nombre, costo, precio) en pesos
PRODUCTOS = [
    ("Mate de ejemplo A", 9000, 22000), ("Mate de ejemplo B", 12000, 30000),
    ("Bombilla de ejemplo", 3000, 8000), ("Yerba de ejemplo 1kg", 4500, 9500),
    ("Termo de ejemplo", 15000, 34000), ("Caja de regalo", 2000, 6000),
    ("Matera de ejemplo", 7000, 17000),
]
MEDIOS = ["MercadoPago", "Efectivo", "Transferencia", "TarjetaWeb"]


def main():
    random.seed(7)  # siempre los mismos datos
    os.makedirs(CARPETA, exist_ok=True)
    if os.path.exists(RUTA):
        os.remove(RUTA)
    con = sqlite3.connect(RUTA)
    con.executescript(ESQUEMA)
    for i, (nombre, costo, precio) in enumerate(PRODUCTOS, 1):
        con.execute("INSERT INTO productos VALUES (?,?,?,?)", (i, nombre, costo * 100, precio * 100))

    inicio, tope = date(2026, 1, 5), date(2026, 10, 26)
    cantidad = 64
    for numero in range(1, cantidad + 1):
        fecha = min(inicio + timedelta(days=int((numero - 1) * 4.6) + random.randint(0, 3)), tope)
        elegidos = random.sample(PRODUCTOS, random.choice([1, 1, 2, 2, 3]))
        costo = sum(c for _, c, _ in elegidos) * 100
        precio = int(sum(p for _, _, p in elegidos) * 100 * random.choice([1, 1, 0.95, 0.9]))
        estado = "Pagado" if numero == cantidad - 1 else "Pedido" if numero == cantidad else "Entregado"
        con.execute("INSERT INTO ventas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (numero, fecha.isoformat(), None, " + ".join(n for n, _, _ in elegidos),
                     costo + 50000, 50000, 0, 0, precio, random.choice(MEDIOS), estado, 0, ""))
        for posicion, (nombre, c, p) in enumerate(elegidos):
            con.execute("INSERT INTO items_venta (venta_numero, posicion, nombre, cantidad, costo_unitario, precio_unitario)"
                        " VALUES (?,?,?,?,?,?)", (numero, posicion, nombre, 1, c * 100, p * 100))
    con.commit()
    con.close()
    print("Base de ejemplo creada en:", RUTA)


if __name__ == "__main__":
    main()
