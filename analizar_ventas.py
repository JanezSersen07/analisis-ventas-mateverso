"""
Análisis de las ventas de Mateverso.

Lee la base de datos SQLite del sistema de ventas (mateverso.db) y genera un
dashboard en un solo archivo HTML, con gráficos y conclusiones calculadas.

Uso:
    python analizar_ventas.py
    python analizar_ventas.py --db ruta/a/mateverso.db --salida dashboard.html

Sin argumentos busca la base en Documentos/Mateverso y deja el dashboard
en esa misma carpeta (fuera del repositorio, porque tiene datos reales).
"""
import argparse
import base64
import html
import io
import os
import sqlite3
import sys
from collections import Counter
from datetime import date
from itertools import combinations

import matplotlib

matplotlib.use("Agg")  # dibuja a imágenes, sin abrir ventanas
import matplotlib.pyplot as plt
import pandas as pd

# Colores de Mateverso
VERDE_OSCURO = "#243516"
VERDE = "#7a9a45"
BRONCE = "#a9782b"
GRIS = "#5d6556"
LINEA = "#d9ddd0"

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MEDIOS = {"MercadoPago": "Mercado Pago", "Efectivo": "Efectivo",
          "Transferencia": "Transferencia", "TarjetaWeb": "Tarjeta web"}


# ---------- Carga de datos ----------

def ruta_por_defecto():
    base = os.path.expanduser("~")
    for carpeta in ("Documents", "Documentos"):
        ruta = os.path.join(base, carpeta, "Mateverso", "mateverso.db")
        if os.path.exists(ruta):
            return ruta
    return os.path.join(base, "Documents", "Mateverso", "mateverso.db")


def cargar(ruta_db):
    """Devuelve (ventas, items). Los importes se guardan en centavos: acá pasan a pesos."""
    # Se abre en modo solo lectura: este programa nunca modifica la base
    con = sqlite3.connect("file:" + ruta_db.replace("\\", "/") + "?mode=ro", uri=True)
    try:
        ventas = pd.read_sql_query("SELECT * FROM ventas", con)
        items = pd.read_sql_query("SELECT * FROM items_venta", con)
    finally:
        con.close()

    for columna in ["costo_total", "bolsa", "sticker", "tarjeta", "precio_venta"]:
        ventas[columna] = ventas[columna] / 100
    ventas["fecha"] = pd.to_datetime(ventas["fecha"])
    ventas["ganancia"] = ventas["precio_venta"] - ventas["costo_total"]
    ventas["mes"] = ventas["fecha"].dt.to_period("M")
    ventas["medio"] = ventas["medio"].map(MEDIOS).fillna(ventas["medio"])

    items["costo_unitario"] = items["costo_unitario"] / 100
    items["precio_unitario"] = items["precio_unitario"] / 100
    items["facturado"] = items["precio_unitario"] * items["cantidad"]
    items["costo"] = items["costo_unitario"] * items["cantidad"]
    items["ganancia"] = items["facturado"] - items["costo"]
    return ventas, items


# ---------- Utilidades ----------

def pesos(valor):
    return "$ " + f"{round(valor):,}".replace(",", ".")


def etiqueta_mes(periodo):
    return f"{MESES[periodo.month - 1]} {str(periodo.year)[2:]}"


def a_imagen(figura):
    """Convierte un gráfico en texto base64 para incrustarlo en el HTML."""
    buffer = io.BytesIO()
    figura.savefig(buffer, format="png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(figura)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def estilo(ejes, titulo=None):
    ejes.spines[["top", "right"]].set_visible(False)
    ejes.spines[["left", "bottom"]].set_color(LINEA)
    ejes.tick_params(colors=GRIS, labelsize=9)
    ejes.yaxis.label.set_color(GRIS)
    ejes.grid(axis="y", color=LINEA, linewidth=0.7)
    ejes.set_axisbelow(True)
    if titulo:
        ejes.set_title(titulo, loc="left", color=VERDE_OSCURO, fontsize=12, fontweight="bold", pad=12)


def en_miles(valor, _posicion=None):
    return f"${valor / 1000:,.0f} mil".replace(",", ".") if valor else "$0"


# ---------- Gráficos ----------

def grafico_mensual(ventas):
    por_mes = ventas.groupby("mes").agg(facturado=("precio_venta", "sum"), ganancia=("ganancia", "sum"))
    figura, ejes = plt.subplots(figsize=(9, 3.6))
    posiciones = range(len(por_mes))
    ejes.bar(posiciones, por_mes["facturado"], color=VERDE, width=0.6, label="Facturado")
    ejes.plot(posiciones, por_mes["ganancia"], color=BRONCE, marker="o", linewidth=2.2, label="Ganancia")
    ejes.set_xticks(list(posiciones))
    ejes.set_xticklabels([etiqueta_mes(p) for p in por_mes.index])
    ejes.yaxis.set_major_formatter(en_miles)
    estilo(ejes, "Facturado y ganancia por mes")
    ejes.legend(frameon=False, labelcolor=GRIS, fontsize=9)
    return a_imagen(figura)


def grafico_productos(items, cuantos=10):
    por_producto = (items.groupby("nombre")
                    .agg(ganancia=("ganancia", "sum"), unidades=("cantidad", "sum"))
                    .sort_values("ganancia", ascending=False).head(cuantos).iloc[::-1])
    figura, ejes = plt.subplots(figsize=(9, 0.45 * len(por_producto) + 1.2))
    barras = ejes.barh(por_producto.index, por_producto["ganancia"], color=VERDE, height=0.62)
    for barra, unidades in zip(barras, por_producto["unidades"]):
        ejes.text(barra.get_width(), barra.get_y() + barra.get_height() / 2,
                  f"  {pesos(barra.get_width())} · {int(unidades)} u.", va="center", color=GRIS, fontsize=8.5)
    ejes.set_xlim(0, por_producto["ganancia"].max() * 1.35)
    ejes.xaxis.set_major_formatter(en_miles)
    estilo(ejes, f"Los {len(por_producto)} productos que más ganancia dejan")
    ejes.grid(axis="y", visible=False)
    ejes.grid(axis="x", color=LINEA, linewidth=0.7)
    return a_imagen(figura)


def grafico_medios(ventas):
    por_medio = ventas.groupby("medio").agg(cantidad=("numero", "count")).sort_values("cantidad")
    figura, ejes = plt.subplots(figsize=(4.4, 3))
    barras = ejes.barh(por_medio.index, por_medio["cantidad"], color=BRONCE, height=0.55)
    total = por_medio["cantidad"].sum()
    for barra in barras:
        ejes.text(barra.get_width(), barra.get_y() + barra.get_height() / 2,
                  f"  {barra.get_width():.0f} ({barra.get_width() / total * 100:.0f}%)", va="center", color=GRIS, fontsize=9)
    ejes.set_xlim(0, por_medio["cantidad"].max() * 1.35)
    estilo(ejes, "Ventas por medio de pago")
    ejes.grid(axis="y", visible=False)
    return a_imagen(figura)


def grafico_dias(ventas):
    por_dia = ventas.groupby(ventas["fecha"].dt.dayofweek).size().reindex(range(7), fill_value=0)
    figura, ejes = plt.subplots(figsize=(4.4, 3))
    ejes.bar(range(7), por_dia.values, color=VERDE, width=0.6)
    ejes.set_xticks(range(7))
    ejes.set_xticklabels([d[:3] for d in DIAS])
    estilo(ejes, "Ventas por día de la semana")
    return a_imagen(figura)


# ---------- Conclusiones ----------

def conclusiones(ventas, items):
    """Frases calculadas a partir de los datos (no escritas a mano)."""
    frases = []
    total = ventas["precio_venta"].sum()
    ganancia = ventas["ganancia"].sum()
    frases.append(f"Se hicieron {len(ventas)} ventas por {pesos(total)}, con una ganancia de "
                  f"{pesos(ganancia)} (margen {ganancia / total * 100:.1f}%).")

    por_mes = ventas.groupby("mes")["ganancia"].sum()
    mejor = por_mes.idxmax()
    frases.append(f"El mejor mes fue {etiqueta_mes(mejor)}, con {pesos(por_mes.max())} de ganancia.")

    if len(por_mes) >= 6:
        ultimos, previos = por_mes.iloc[-3:].sum(), por_mes.iloc[-6:-3].sum()
        if previos > 0:
            cambio = (ultimos / previos - 1) * 100
            tendencia = "creció" if cambio >= 0 else "bajó"
            frases.append(f"En los últimos 3 meses la ganancia {tendencia} {abs(cambio):.0f}% "
                          f"respecto de los 3 meses anteriores.")

    if len(items):
        por_producto = items.groupby("nombre").agg(ganancia=("ganancia", "sum"), unidades=("cantidad", "sum"))
        estrella = por_producto["ganancia"].idxmax()
        masvendido = por_producto["unidades"].idxmax()
        if estrella == masvendido:
            frases.append(f"{estrella} es a la vez el producto que más ganancia deja y el más vendido.")
        else:
            frases.append(f"El producto que más ganancia deja es {estrella}; el más vendido en unidades es {masvendido}.")

        por_venta = items.groupby("venta_numero")["nombre"].nunique()
        con_varios = (por_venta > 1).mean() * 100
        frases.append(f"El {con_varios:.0f}% de las ventas incluye más de un producto distinto.")

        grabadas = items[items["nombre"].str.contains("Grabado", case=False, na=False)]["venta_numero"].nunique()
        if grabadas:
            frases.append(f"{grabadas} ventas incluyeron un grabado ({grabadas / len(ventas) * 100:.0f}% del total).")

    dia = ventas.groupby(ventas["fecha"].dt.dayofweek).size().idxmax()
    frases.append(f"El día con más ventas es el {DIAS[dia]}.")

    medio = ventas["medio"].value_counts()
    if len(medio) > 1:
        frases.append(f"El medio de pago más usado es {medio.index[0]} ({medio.iloc[0] / len(ventas) * 100:.0f}% de las ventas).")
    return frases


def tabla_combos(items, cuantos=5):
    """Pares de productos que se compraron juntos en la misma venta."""
    pares = Counter()
    for _, grupo in items.groupby("venta_numero"):
        nombres = sorted(set(grupo["nombre"]))
        for par in combinations(nombres, 2):
            pares[par] += 1
    return [(a, b, n) for (a, b), n in pares.most_common(cuantos) if n > 1]


def tabla_pendientes(ventas, hoy):
    pendientes = ventas[ventas["estado"] != "Entregado"].sort_values("fecha")
    filas = []
    for _, v in pendientes.iterrows():
        dias = max(0, (pd.Timestamp(hoy) - v["fecha"]).days)
        filas.append((int(v["numero"]), v["fecha"].strftime("%d/%m/%y"), v["estado"], dias, v["precio_venta"]))
    return filas


# ---------- HTML ----------

def construir_html(ventas, items, hoy):
    graficos = {
        "mensual": grafico_mensual(ventas),
        "productos": grafico_productos(items) if len(items) else None,
        # Si todas las ventas usan el mismo medio de pago, ese gráfico no aporta nada
        "medios": grafico_medios(ventas) if ventas["medio"].nunique() > 1 else None,
        "dias": grafico_dias(ventas),
    }
    frases = conclusiones(ventas, items)
    combos = tabla_combos(items) if len(items) else []
    pendientes = tabla_pendientes(ventas, hoy)
    total = ventas["precio_venta"].sum()
    ganancia = ventas["ganancia"].sum()

    def imagen(clave, texto):
        if graficos[clave] is None:
            return ""
        return f'<img alt="{html.escape(texto)}" src="data:image/png;base64,{graficos[clave]}">'

    def cifra(nombre, valor):
        return f'<div class="cifra"><span>{nombre}</span><b>{valor}</b></div>'

    lista = "".join(f"<li>{html.escape(f)}</li>" for f in frases)
    filas_combos = "".join(
        f"<tr><td>{html.escape(a)} + {html.escape(b)}</td><td class='n'>{n}</td></tr>" for a, b, n in combos)
    filas_pend = "".join(
        f"<tr><td>#{n}</td><td>{f}</td><td>{e}</td><td class='n'>{d}</td><td class='n'>{pesos(p)}</td></tr>"
        for n, f, e, d, p in pendientes)

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard de ventas · Mateverso</title>
<style>
  :root {{ --verde: {VERDE_OSCURO}; --bronce: {BRONCE}; --gris: {GRIS}; --linea: {LINEA}; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Segoe UI", system-ui, sans-serif; color: #1d2318; background: #fcfbf7; line-height: 1.5; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 32px 20px 60px; }}
  h1 {{ margin: 0; font-size: 1.9rem; color: var(--verde); }}
  h2 {{ font-size: 1.15rem; color: var(--verde); margin: 36px 0 10px; }}
  .sub {{ color: var(--gris); margin: 4px 0 24px; }}
  .cifras {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }}
  .cifra {{ background: #fff; border: 1px solid var(--linea); border-radius: 10px; padding: 14px 16px; }}
  .cifra span {{ display: block; color: var(--gris); font-size: .85rem; }}
  .cifra b {{ font-size: 1.5rem; color: var(--verde); }}
  .conclusiones {{ background: #e6ebd8; border-radius: 10px; padding: 14px 18px 14px 36px; margin: 0; }}
  .conclusiones li {{ margin: 4px 0; }}
  img {{ max-width: 100%; height: auto; background: #fff; border: 1px solid var(--linea); border-radius: 10px; }}
  .par {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; border: 1px solid var(--linea); border-radius: 10px; }}
  th, td {{ text-align: left; padding: 8px 12px; border-top: 1px solid var(--linea); }}
  th {{ color: var(--gris); font-weight: 500; font-size: .85rem; border-top: 0; }}
  .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .nota {{ color: var(--gris); font-size: .85rem; margin-top: 36px; }}
</style>
</head>
<body>
<main>
  <h1>Dashboard de ventas · Mateverso</h1>
  <p class="sub">Generado el {hoy.strftime("%d/%m/%Y")} desde la base de datos del sistema de ventas.</p>

  <div class="cifras">
    {cifra("Ventas", len(ventas))}
    {cifra("Facturado", pesos(total))}
    {cifra("Ganancia", pesos(ganancia))}
    {cifra("Margen", f"{ganancia / total * 100:.1f}%")}
    {cifra("Ticket promedio", pesos(total / len(ventas)))}
  </div>

  <h2>Lo que dicen los datos</h2>
  <ul class="conclusiones">{lista}</ul>

  <h2>Evolución</h2>
  {imagen("mensual", "Facturado y ganancia por mes")}

  <h2>Productos</h2>
  {imagen("productos", "Productos con más ganancia")}
  {"<h2>Se compran juntos</h2><table><tr><th>Combinación</th><th class='n'>Ventas</th></tr>" + filas_combos + "</table>" if combos else ""}

  <h2>Cómo y cuándo se vende</h2>
  <div class="par">{imagen("medios", "Ventas por medio de pago")}{imagen("dias", "Ventas por día de la semana")}</div>

  {"<h2>Pendientes</h2><table><tr><th>Venta</th><th>Fecha</th><th>Estado</th><th class='n'>Días</th><th class='n'>Monto</th></tr>" + filas_pend + "</table>" if pendientes else ""}

  <p class="nota">La ganancia por producto sale del detalle de cada venta y no incluye bolsa, sticker ni tarjeta;
  la ganancia total de cada venta sí los descuenta.</p>
</main>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Dashboard de ventas de Mateverso")
    parser.add_argument("--db", default=ruta_por_defecto(), help="ruta de mateverso.db")
    parser.add_argument("--salida", help="archivo HTML de salida (por defecto, junto a la base)")
    args = parser.parse_args()

    if not os.path.exists(args.db):
        sys.exit(f"No encuentro la base de datos en: {args.db}\nIndicá la ruta con --db.")

    ventas, items = cargar(args.db)
    if ventas.empty:
        sys.exit("La base no tiene ventas todavía: no hay nada para analizar.")

    salida = args.salida or os.path.join(os.path.dirname(os.path.abspath(args.db)), "dashboard-ventas.html")
    contenido = construir_html(ventas, items, date.today())
    with open(salida, "w", encoding="utf-8") as archivo:
        archivo.write(contenido)
    print(f"Listo: {len(ventas)} ventas analizadas.")
    print(f"Dashboard guardado en: {salida}")


if __name__ == "__main__":
    main()
