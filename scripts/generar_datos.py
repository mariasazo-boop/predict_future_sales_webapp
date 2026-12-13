"""Genera los datos agregados y ligeros del dashboard en ``data/``.

``sales_train.csv`` pesa más de 100 MB y no se sube a GitHub. Este script
lo limpia con las mismas reglas del EDA (Proyecto #1), lo agrega por mes,
tienda y producto y guarda archivos pequeños que sí se versionan.

Uso::

    python scripts/generar_datos.py --crudos ../Proyecto_1/data/raw
"""

import argparse
from pathlib import Path

import pandas as pd

DESTINO = Path(__file__).resolve().parents[1] / "data"

# Reglas de limpieza del EDA (iguales a las del pipeline del Proyecto #2).
MAPA_TIENDAS = {0: 57, 1: 58, 11: 10}
PRECIO_MAX = 100_000
CANTIDAD_MAX = 1_000

CATEGORIAS_ES = {
    0: "PC - Audífonos",
    1: "Accesorios - PS2",
    2: "Accesorios - PS3",
    3: "Accesorios - PS4",
    4: "Accesorios - PSP",
    5: "Accesorios - PSVita",
    6: "Accesorios - XBOX 360",
    7: "Accesorios - XBOX ONE",
    8: "Boletos (digital)",
    9: "Envío de productos",
    10: "Consolas - PS2",
    11: "Consolas - PS3",
    12: "Consolas - PS4",
    13: "Consolas - PSP",
    14: "Consolas - PSVita",
    15: "Consolas - XBOX 360",
    16: "Consolas - XBOX ONE",
    17: "Consolas - Otras",
    18: "Juegos - PS2",
    19: "Juegos - PS3",
    20: "Juegos - PS4",
    21: "Juegos - PSP",
    22: "Juegos - PSVita",
    23: "Juegos - XBOX 360",
    24: "Juegos - XBOX ONE",
    25: "Juegos - Accesorios para juegos",
    26: "Juegos Android - Digital",
    27: "Juegos MAC - Digital",
    28: "Juegos PC - Ediciones adicionales",
    29: "Juegos PC - Ediciones de colección",
    30: "Juegos PC - Ediciones estándar",
    31: "Juegos PC - Digital",
    32: "Tarjetas de pago (cine, música, juegos)",
    33: "Tarjetas de pago - Live!",
    34: "Tarjetas de pago - Live! (digital)",
    35: "Tarjetas de pago - PSN",
    36: "Tarjetas de pago - Windows (digital)",
    37: "Cine - Blu-Ray",
    38: "Cine - Blu-Ray 3D",
    39: "Cine - Blu-Ray 4K",
    40: "Cine - DVD",
    41: "Cine - De colección",
    42: "Libros - Artbooks y enciclopedias",
    43: "Libros - Audiolibros",
    44: "Libros - Audiolibros (digital)",
    45: "Libros - Audiolibros 1C",
    46: "Libros - Negocios",
    47: "Libros - Cómics y manga",
    48: "Libros - Computación",
    49: "Libros - Material metodológico 1C",
    50: "Libros - Postales",
    51: "Libros - Divulgación",
    52: "Libros - Guías de viaje",
    53: "Libros - Ficción",
    54: "Libros - Digital",
    55: "Música - CD de producción local",
    56: "Música - CD de sello discográfico",
    57: "Música - MP3",
    58: "Música - Vinilo",
    59: "Música - Video musical",
    60: "Música - Ediciones de regalo",
    61: "Regalos - Artículos de marca",
    62: "Regalos - Gadgets, robots y deporte",
    63: "Regalos - Peluches",
    64: "Regalos - Juegos de mesa",
    65: "Regalos - Juegos de mesa (compactos)",
    66: "Regalos - Postales y calcomanías",
    67: "Regalos - Didácticos",
    68: "Regalos - Certificados y servicios",
    69: "Regalos - Souvenirs",
    70: "Regalos - Souvenirs (colgantes)",
    71: "Regalos - Bolsos, álbumes y mousepads",
    72: "Regalos - Figuras",
    73: "Software - 1C:Enterprise 8",
    74: "Software - MAC (digital)",
    75: "Software - Hogar y oficina",
    76: "Software - Hogar y oficina (digital)",
    77: "Software - Educativo",
    78: "Software - Educativo (digital)",
    79: "Servicios internos",
    80: "Servicios internos - Boletos",
    81: "Medios vírgenes (en husillo)",
    82: "Medios vírgenes (por unidad)",
    83: "Baterías",
}


def limpiar_ventas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Aplica la limpieza del EDA a las ventas diarias.

    Args:
        ventas: Contenido de ``sales_train.csv``.

    Returns:
        Ventas sin duplicados, sin precios inválidos ni outliers extremos
        y con las tiendas duplicadas unificadas.
    """
    v = ventas.drop_duplicates()
    v = v[
        (v.item_price > 0)
        & (v.item_price <= PRECIO_MAX)
        & (v.item_cnt_day <= CANTIDAD_MAX)
    ].copy()
    v["shop_id"] = v.shop_id.replace(MAPA_TIENDAS)
    return v


def agregar_mensual(
    ventas: pd.DataFrame, productos: pd.DataFrame
) -> pd.DataFrame:
    """Agrega las ventas diarias por mes, tienda y producto.

    Args:
        ventas: Ventas diarias limpias.
        productos: Catálogo con ``item_id`` e ``item_category_id``.

    Returns:
        Tabla con unidades e ingresos por mes, tienda y producto.
    """
    ventas = ventas.assign(ingreso=ventas.item_price * ventas.item_cnt_day)
    mensual = ventas.groupby(
        ["date_block_num", "shop_id", "item_id"], as_index=False
    ).agg(unidades=("item_cnt_day", "sum"), ingresos=("ingreso", "sum"))
    mensual = mensual.merge(
        productos[["item_id", "item_category_id"]], on="item_id"
    )
    return mensual.astype(
        {
            "date_block_num": "int8",
            "shop_id": "int8",
            "item_id": "int32",
            "item_category_id": "int8",
            "unidades": "int32",
            "ingresos": "float32",
        }
    )


def catalogo_categorias(categorias: pd.DataFrame) -> pd.DataFrame:
    """Agrega el nombre y el grupo en español a cada categoría.

    Args:
        categorias: Contenido de ``item_categories.csv``.

    Returns:
        Categorías con nombre original, nombre y grupo en español.
    """
    cat = categorias.rename(columns={"item_category_name": "nombre_ru"})
    cat["nombre"] = cat.item_category_id.map(CATEGORIAS_ES)
    cat["grupo"] = (
        cat.nombre.str.split(" - ").str[0].str.split(" (", regex=False)
    ).str[0]
    return cat[["item_category_id", "nombre", "grupo", "nombre_ru"]]


def catalogo_tiendas(tiendas: pd.DataFrame) -> pd.DataFrame:
    """Deja una fila por tienda activa (sin las duplicadas 0, 1 y 11).

    Args:
        tiendas: Contenido de ``shops.csv``.

    Returns:
        Tiendas con su nombre original y su ciudad.
    """
    t = tiendas[~tiendas.shop_id.isin(MAPA_TIENDAS)].copy()
    t = t.rename(columns={"shop_name": "nombre"})
    t["ciudad"] = t.nombre.str.replace("!", "", regex=False).str.split().str[0]
    return t[["shop_id", "nombre", "ciudad"]]


def main() -> None:
    """Lee los CSV crudos y escribe los archivos agregados en ``data/``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--crudos",
        type=Path,
        required=True,
        help="Carpeta con los CSV originales de Kaggle",
    )
    args = parser.parse_args()
    DESTINO.mkdir(exist_ok=True)

    productos = pd.read_csv(args.crudos / "items.csv")
    ventas = limpiar_ventas(pd.read_csv(args.crudos / "sales_train.csv"))
    mensual = agregar_mensual(ventas, productos)
    mensual.to_parquet(DESTINO / "ventas_mensuales.parquet", index=False)

    # Catálogo completo: incluye productos nuevos (sin ventas) del test.
    productos.rename(columns={"item_name": "nombre"}).to_parquet(
        DESTINO / "productos.parquet", index=False
    )
    catalogo_categorias(
        pd.read_csv(args.crudos / "item_categories.csv")
    ).to_csv(DESTINO / "categorias.csv", index=False)
    catalogo_tiendas(pd.read_csv(args.crudos / "shops.csv")).to_csv(
        DESTINO / "tiendas.csv", index=False
    )
    print(f"Datos agregados guardados en {DESTINO}")


if __name__ == "__main__":
    main()
