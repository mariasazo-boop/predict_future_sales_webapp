# Web app · Predict Future Sales

Aplicación en **Streamlit** para el equipo de negocio de 1C Company:

- **Dashboard**: analítica de las ventas históricas (enero 2013 - octubre
  2015). Funciona sin el API.
- **Predicción**: estima las ventas mensuales (`item_cnt_month`) de una o
  varias combinaciones tienda-producto con el API de predicción
  (repositorio `predict_future_sales_api`). La web app **no carga el
  modelo**: solo lo usa a través del API.

## Cómo ejecutarla

Requiere Python 3.12.

```bash
cd predict_future_sales_webapp
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py            # http://localhost:8501
```

Para la Predicción, el API debe estar corriendo (en otra terminal):

```bash
cd predict_future_sales_api
uvicorn app.main:app --reload   # http://127.0.0.1:8000
```

La URL del API se configura en `core/config.py` o con la variable de
entorno `SALES_API_URL` (por defecto `http://127.0.0.1:8000`):

```bash
set SALES_API_URL=http://127.0.0.1:8000        # Windows (cmd)
export SALES_API_URL=http://127.0.0.1:8000     # macOS/Linux
```

## Datos del dashboard

`sales_train.csv` pesa más de 100 MB y no se sube al repositorio. En
`data/` se versionan archivos agregados y ligeros (≈9 MB en total):

| Archivo | Contenido |
|---|---|
| `ventas_mensuales.parquet` | Unidades e ingresos por mes, tienda y producto (con su categoría) |
| `productos.parquet` | Catálogo de productos (nombre original en ruso) |
| `categorias.csv` | Categorías con nombre y grupo **en español** y nombre original |
| `tiendas.csv` | Tiendas activas con nombre original y ciudad |

Las ventas se limpian con las reglas del EDA (Proyecto #1): sin duplicados,
sin precios ≤ 0 ni outliers extremos (precio > 100,000 o cantidad > 1,000)
y con las tiendas duplicadas unificadas (0→57, 1→58, 11→10). Para
regenerarlos con los CSV de Kaggle:

```bash
python scripts/generar_datos.py --crudos ../Proyecto_1/data/raw
```

Los nombres de tiendas y productos se muestran en ruso junto con su ID; las
categorías se tradujeron al español.

## Estructura (capas)

```
app.py                  # Entrada: configuración de página, menú y vista activa
.streamlit/config.toml  # Tema claro y oscuro
core/config.py          # Rutas, URL del API, menú, nombres en español, paletas
services/data.py        # Carga de datos (con caché), filtros, agregaciones, validaciones
services/api.py         # Cliente HTTP del API y manejo de errores
components/             # Menú, filtros, KPIs, gráficas, formularios, modales, tema
views/dashboard.py      # Vista Dashboard
views/prediccion.py     # Vista Predicción
data/                   # Datos agregados para el dashboard
scripts/generar_datos.py
```

Regla de capas: `views/` arma la pantalla, `components/` dibuja piezas
reutilizables, `services/` obtiene datos (archivo o API) sin dibujar nada y
`core/` guarda la configuración.

## Dashboard

- **Filtros** en una fila: tienda (selección múltiple), categoría
  (selección múltiple) y rango de meses.
- **KPIs**: unidades vendidas, ingresos, ventas mensuales promedio, tienda
  y producto con más ventas. Con filtros activos, cada KPI muestra su
  variación porcentual contra el total.
- **Gráficas** (una por fila): evolución mensual (unidades e ingresos en dos
  paneles), ventas por tienda, ventas por categoría, productos más
  vendidos, heatmap tienda × mes y estacionalidad por mes del año (dos
  paneles, sin doble eje Y).
- **Tabla desplegable** con los datos filtrados (mes × tienda × categoría).

## Predicción

### Variables de entrada

El pipeline del Proyecto #2 recibe solo `shop_id`, `item_id` y
`date_block_num`. Los formularios usan estos controles:

| Variable | Control |
|---|---|
| Tienda (`shop_id`) | Lista desplegable con búsqueda: muestra "ID · nombre", envía el ID |
| Categoría | Lista desplegable con búsqueda (en español); filtra los productos |
| Producto (`item_id`) | Lista desplegable con búsqueda: muestra "ID · nombre", envía el ID |
| Mes (`date_block_num`) | Campo numérico con flechas (12-34) y opción **No disponible** (se envía `null` y el API usa noviembre 2015) |

Valores iniciales (combinación típica, calculada en el último mes): la
tienda y la categoría más frecuentes, el producto más vendido de esa
categoría y el mes 34 (noviembre 2015, el mes objetivo).

### Decisión sobre los lags

Siguiendo la sugerencia del enunciado, **los lags no se piden al usuario**.
El pipeline los calcula dentro del API a partir del historial que guarda,
con la regla anti-fuga (solo meses anteriores al que se predice). La
sección plegable **Historial de ventas (calculado)** muestra, como
referencia, las ventas del par en m-1, m-2, m-3, m-6 y m-12. La sección
**Precio** muestra el precio promedio histórico del producto, o "No
disponible" si no tiene ventas previas (el API lo imputa con la mediana de
su categoría). Esos valores se calculan con los mismos datos de `data/`.

### Una y varias combinaciones

- **Una combinación**: formulario en secciones plegables (tienda y
  producto, mes a predecir, historial, precio). El botón **Predecir** llama a
  `/predict_one_row` y abre un modal con las unidades estimadas, la fecha
  `dd/mm/aaaa - HH:mm:ss` y el UUID.
- **Varias combinaciones**: matriz donde cada fila es una variable y cada
  columna un par ("Par 1", "Par 2", …), con las mismas secciones. Botones
  **+** (agrega un par típico) y **-** (quita el último), de 1 a 8 pares. El
  botón **Predecir n pares** llama a `/predict_multiple_rows` y abre un
  modal con una tabla: par, predicción, fecha, UUID y error de cada fila.

### Validaciones de coherencia

El API no valida la coherencia entre columnas; la app evita combinaciones
imposibles y deshabilita el botón si alguna persiste:

- El producto siempre pertenece a la categoría elegida (la lista se filtra).
- Solo se ofrecen tiendas con ventas en el mes anterior al que se predice
  (una tienda cerrada o que aún no abría no puede tener ventas).
- El mes está entre 12 (primer mes con los 12 meses de historia que usan
  los lags) y 34.

### Manejo de errores

Mensajes en español distintos para cada caso: el API no está corriendo
(error de conexión), tardó demasiado (timeout), rechazó los datos (422) o
no tiene el modelo cargado (503). El menú lateral indica si el API está
conectado.

## Identidad visual

Paleta sobria de azul marino, verde azulado y arena, con tema claro y
oscuro en `.streamlit/config.toml` (se cambia en el menú ⋮ › Settings). Las
gráficas leen el tema activo (`st.context.theme`) y ajustan su paleta.

## Estilo

Código y textos en español, PEP 8 con líneas de máximo 79 caracteres, tipos
en parámetros y retornos y docstrings estilo Google:

```bash
pip install ruff==0.17.7
ruff check . && ruff format --check .
```
