# Análisis de ventas de Mateverso

Script en Python que lee la base de datos del [sistema de ventas de Mateverso](https://github.com/JanezSersen07/sistema-pedidos-mateverso) y genera un **dashboard** en un solo archivo HTML: cifras clave, conclusiones calculadas de los datos y gráficos de evolución, productos, medios de pago y días de venta.

![Dashboard de ejemplo](ejemplo/captura-dashboard.png)

> La captura y el archivo de la carpeta `ejemplo/` usan **datos inventados**. Los datos reales del negocio no se publican: el dashboard real se genera en tu compu, fuera del repo.

## Qué responde

- ¿Cuánto se factura, cuánto se gana y con qué margen? ¿Cómo evolucionó mes a mes?
- ¿Qué productos dejan más ganancia y cuáles se venden más?
- ¿Qué productos se compran juntos?
- ¿Qué medio de pago y qué día de la semana concentran más ventas?
- ¿Qué pedidos siguen pendientes y hace cuántos días?

Las conclusiones del dashboard (la caja verde) se arman con código a partir de los datos, no se escriben a mano.

## Cómo usarlo

```
pip install -r requirements.txt
python analizar_ventas.py
```

Sin argumentos busca `mateverso.db` en `Documentos\Mateverso` y deja `dashboard-ventas.html` en esa misma carpeta, fuera del repo. Abrilo con doble clic.

Para usar otra base o elegir dónde guardar el resultado:

```
python analizar_ventas.py --db ruta\a\mateverso.db --salida dashboard.html
```

### Probarlo sin datos reales

```
python crear_datos_ejemplo.py
python analizar_ventas.py --db ejemplo/mateverso-ejemplo.db --salida ejemplo/dashboard-ejemplo.html
```

## Cómo está hecho

- `sqlite3` abre la base en **modo solo lectura**: el análisis nunca modifica tus ventas.
- `pandas` carga las tablas `ventas` e `items_venta`, pasa los importes de centavos a pesos y agrupa por mes, producto, medio y día.
- `matplotlib` dibuja los gráficos, que se incrustan en el HTML como imágenes, así el archivo es independiente.
- La ganancia por producto sale del detalle de cada venta y no incluye bolsa, sticker ni tarjeta; la ganancia total de cada venta sí los descuenta.

## Tecnologías

Python, pandas, matplotlib, SQLite

## Autor

Janez · Estudiante de la Tecnicatura Universitaria en Programación (UTN Haedo)
