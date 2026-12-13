"""Configuración de la web app: rutas, URL del API, menú y textos."""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_DATOS = RAIZ / "data"
RUTA_VENTAS = DIR_DATOS / "ventas_mensuales.parquet"
RUTA_PRODUCTOS = DIR_DATOS / "productos.parquet"
RUTA_CATEGORIAS = DIR_DATOS / "categorias.csv"
RUTA_TIENDAS = DIR_DATOS / "tiendas.csv"

# API de predicción (repositorio predict_future_sales_api).
API_URL = os.getenv("SALES_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT_CONEXION = 3  # segundos para establecer la conexión
TIMEOUT_RESPUESTA = 30  # segundos para recibir la predicción
TIMEOUT_SALUD = 2

TITULO_APP = "Ventas 1C Company"

MENU = {
    "dashboard": {
        "nombre": "Dashboard",
        "icono": ":material/monitoring:",
        "frase": "Analítica de las ventas históricas (2013-2015).",
    },
    "prediccion": {
        "nombre": "Predicción",
        "icono": ":material/online_prediction:",
        "frase": (
            "Estimación con el API para una o varias combinaciones "
            "tienda-producto."
        ),
    },
}

# date_block_num: 0 = enero 2013 ... 33 = octubre 2015, 34 = noviembre 2015.
ANIO_INICIAL = 2013
MES_PRONOSTICO = 34
# El lag más largo del modelo es de 12 meses.
MES_MIN_PREDICCION = 12
MAX_PARES = 8
LAGS_PAR = (1, 2, 3, 6, 12)

MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
    "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]  # fmt: skip
MESES_CORTOS = [m[:3] for m in MESES]

# Nombres en español para negocio.
COLUMNAS = {
    "date_block_num": "Mes (índice)",
    "periodo": "Periodo",
    "shop_id": "ID tienda",
    "tienda": "Tienda",
    "item_category_id": "ID categoría",
    "categoria": "Categoría",
    "grupo": "Grupo de categoría",
    "item_id": "ID producto",
    "producto": "Producto",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (RUB)",
}

CODIGO_NO_DISPONIBLE = "NA"

# Paleta sobria del grupo: azul marino, verde azulado y arena.
PALETAS = {
    "light": {
        "primario": "#1F4E79",
        "secundario": "#2A9D8F",
        "acento": "#C08A3E",
        "texto": "#1E2A36",
        "texto_suave": "#5B6B7A",
        "rejilla": "#E3E8EE",
        "escala": ["#F3F6F9", "#A9C6DE", "#4A7DAA", "#1F4E79", "#0E2A45"],
    },
    "dark": {
        "primario": "#7FB3E0",
        "secundario": "#5CC8BA",
        "acento": "#E0B36E",
        "texto": "#E6EDF3",
        "texto_suave": "#9FB0C0",
        "rejilla": "#2B3642",
        "escala": ["#16202A", "#1F4E79", "#3F78AB", "#7FB3E0", "#D6E8F7"],
    },
}
