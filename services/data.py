"""Carga de datos (con caché), filtros, agregaciones y validaciones.

Esta capa no dibuja nada: solo devuelve tablas y valores.
"""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from core.config import (
    ANIO_INICIAL,
    LAGS_PAR,
    MES_MIN_PREDICCION,
    MES_PRONOSTICO,
    MESES,
    MESES_CORTOS,
    RUTA_CATEGORIAS,
    RUTA_PRODUCTOS,
    RUTA_TIENDAS,
    RUTA_VENTAS,
)


# ----------------------------------------------------------------------------
# Carga
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando ventas...")
def cargar_ventas() -> pd.DataFrame:
    """Lee las ventas agregadas por mes, tienda y producto.

    Returns:
        Tabla con ``date_block_num``, ``shop_id``, ``item_id``,
        ``item_category_id``, ``unidades`` e ``ingresos``.
    """
    ventas = pd.read_parquet(RUTA_VENTAS)
    # El archivo usa int8 para pesar poco; se amplía para evitar
    # desbordamientos en operaciones como 2013 + mes // 12.
    return ventas.astype(
        {"date_block_num": "int16", "shop_id": "int16",
         "item_category_id": "int16"}
    )  # fmt: skip


@st.cache_data
def cargar_tiendas() -> pd.DataFrame:
    """Lee el catálogo de tiendas con su etiqueta "ID · nombre".

    Returns:
        Tiendas indexadas por ``shop_id``.
    """
    t = pd.read_csv(RUTA_TIENDAS)
    t["etiqueta"] = t.shop_id.astype(str) + " · " + t.nombre
    return t.set_index("shop_id")


@st.cache_data
def cargar_categorias() -> pd.DataFrame:
    """Lee el catálogo de categorías con nombres en español.

    Returns:
        Categorías indexadas por ``item_category_id``.
    """
    c = pd.read_csv(RUTA_CATEGORIAS)
    c["etiqueta"] = c.item_category_id.astype(str) + " · " + c.nombre
    return c.set_index("item_category_id")


@st.cache_data
def cargar_productos() -> pd.DataFrame:
    """Lee el catálogo de productos con su etiqueta "ID · nombre".

    Returns:
        Productos indexados por ``item_id``.
    """
    p = pd.read_parquet(RUTA_PRODUCTOS)
    p["etiqueta"] = p.item_id.astype(str) + " · " + p.nombre
    return p.set_index("item_id")


# ----------------------------------------------------------------------------
# Fechas
# ----------------------------------------------------------------------------
def nombre_mes(bloque: int, corto: bool = True) -> str:
    """Convierte un ``date_block_num`` en texto ("Nov 2015").

    Args:
        bloque: Índice del mes (0 = enero 2013).
        corto: Si True usa la abreviatura del mes.

    Returns:
        Mes y año en español.
    """
    meses = MESES_CORTOS if corto else MESES
    return f"{meses[bloque % 12]} {ANIO_INICIAL + bloque // 12}"


def meses_disponibles() -> list[int]:
    """Devuelve los meses con ventas registradas.

    Returns:
        Lista ordenada de ``date_block_num``.
    """
    return sorted(int(m) for m in cargar_ventas().date_block_num.unique())


# ----------------------------------------------------------------------------
# Filtros y agregaciones del dashboard
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Filtros:
    """Selección del usuario en el dashboard.

    Attributes:
        tiendas: IDs de tienda (vacío = todas).
        categorias: IDs de categoría (vacío = todas).
        mes_inicio: Primer ``date_block_num`` del rango.
        mes_fin: Último ``date_block_num`` del rango.
    """

    tiendas: tuple[int, ...]
    categorias: tuple[int, ...]
    mes_inicio: int
    mes_fin: int

    def activos(self, meses: list[int]) -> bool:
        """Indica si algún filtro restringe los datos.

        Args:
            meses: Meses disponibles en los datos.

        Returns:
            True si hay alguna restricción.
        """
        return bool(
            self.tiendas
            or self.categorias
            or self.mes_inicio > meses[0]
            or self.mes_fin < meses[-1]
        )


@st.cache_data(show_spinner=False)
def filtrar(filtros: Filtros) -> pd.DataFrame:
    """Aplica los filtros a las ventas mensuales.

    Args:
        filtros: Tiendas, categorías y rango de meses.

    Returns:
        Subconjunto de las ventas.
    """
    v = cargar_ventas()
    mascara = v.date_block_num.between(filtros.mes_inicio, filtros.mes_fin)
    if filtros.tiendas:
        mascara &= v.shop_id.isin(filtros.tiendas)
    if filtros.categorias:
        mascara &= v.item_category_id.isin(filtros.categorias)
    return v[mascara]


@dataclass(frozen=True)
class Kpis:
    """Indicadores principales de un conjunto de ventas.

    Attributes:
        unidades: Unidades vendidas.
        ingresos: Ingresos en rublos.
        promedio_mensual: Unidades promedio por mes.
        tienda_lider: ID de la tienda con más unidades.
        unidades_lider: Unidades de la tienda líder.
        producto_lider: ID del producto con más unidades.
        unidades_producto: Unidades del producto líder.
    """

    unidades: float
    ingresos: float
    promedio_mensual: float
    tienda_lider: int | None
    unidades_lider: float
    producto_lider: int | None
    unidades_producto: float


def calcular_kpis(ventas: pd.DataFrame) -> Kpis:
    """Calcula los KPIs de un conjunto de ventas.

    Args:
        ventas: Ventas mensuales (filtradas o completas).

    Returns:
        Los indicadores calculados.
    """
    if ventas.empty:
        return Kpis(0, 0, 0, None, 0, None, 0)
    por_mes = ventas.groupby("date_block_num").unidades.sum()
    por_tienda = ventas.groupby("shop_id").unidades.sum()
    por_producto = ventas.groupby("item_id").unidades.sum()
    return Kpis(
        unidades=float(ventas.unidades.sum()),
        ingresos=float(ventas.ingresos.sum()),
        promedio_mensual=float(por_mes.mean()),
        tienda_lider=int(por_tienda.idxmax()),
        unidades_lider=float(por_tienda.max()),
        producto_lider=int(por_producto.idxmax()),
        unidades_producto=float(por_producto.max()),
    )


@st.cache_data(show_spinner=False)
def kpis_totales() -> Kpis:
    """Calcula los KPIs de todo el histórico (referencia sin filtros).

    Returns:
        KPIs sin filtros.
    """
    return calcular_kpis(cargar_ventas())


def variacion(valor: float, referencia: float) -> float | None:
    """Variación porcentual de un valor contra su referencia.

    Args:
        valor: Valor filtrado.
        referencia: Valor total.

    Returns:
        Porcentaje de variación o None si la referencia es cero.
    """
    if not referencia:
        return None
    return (valor / referencia - 1) * 100


def serie_mensual(ventas: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por mes.

    Args:
        ventas: Ventas filtradas.

    Returns:
        Tabla con ``date_block_num``, ``periodo``, unidades e ingresos.
    """
    s = ventas.groupby("date_block_num", as_index=False)[
        ["unidades", "ingresos"]
    ].sum()
    s["periodo"] = pd.to_datetime(
        {
            "year": ANIO_INICIAL + s.date_block_num // 12,
            "month": s.date_block_num % 12 + 1,
            "day": 1,
        }
    )
    return s


def ventas_por_tienda(ventas: pd.DataFrame) -> pd.DataFrame:
    """Unidades por tienda, de mayor a menor.

    Args:
        ventas: Ventas filtradas.

    Returns:
        Tabla con ``shop_id``, ``tienda`` y ``unidades``.
    """
    t = ventas.groupby("shop_id", as_index=False).unidades.sum()
    t["tienda"] = t.shop_id.map(cargar_tiendas().etiqueta)
    return t.sort_values("unidades", ascending=False)


def ventas_por_categoria(ventas: pd.DataFrame) -> pd.DataFrame:
    """Unidades por categoría, de mayor a menor.

    Args:
        ventas: Ventas filtradas.

    Returns:
        Tabla con ``item_category_id``, ``categoria`` y ``unidades``.
    """
    c = ventas.groupby("item_category_id", as_index=False).unidades.sum()
    c["categoria"] = c.item_category_id.map(cargar_categorias().etiqueta)
    return c.sort_values("unidades", ascending=False)


def top_productos(ventas: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Productos más vendidos.

    Args:
        ventas: Ventas filtradas.
        n: Número de productos.

    Returns:
        Tabla con ``item_id``, ``producto``, ``categoria`` y ``unidades``.
    """
    p = ventas.groupby("item_id", as_index=False).unidades.sum()
    p = p.nlargest(n, "unidades")
    productos = cargar_productos()
    p["producto"] = p.item_id.map(productos.etiqueta)
    p["categoria"] = p.item_id.map(productos.item_category_id).map(
        cargar_categorias().nombre
    )
    return p


def matriz_tienda_mes(ventas: pd.DataFrame) -> pd.DataFrame:
    """Unidades por tienda (filas) y mes (columnas).

    Args:
        ventas: Ventas filtradas.

    Returns:
        Tabla pivote ordenada por ventas totales de la tienda.
    """
    m = ventas.pivot_table(
        index="shop_id",
        columns="date_block_num",
        values="unidades",
        aggfunc="sum",
    )
    m = m.loc[m.sum(axis=1).sort_values(ascending=False).index]
    m.index = m.index.map(cargar_tiendas().etiqueta)
    m.columns = [nombre_mes(int(c)) for c in m.columns]
    return m


def estacionalidad(ventas: pd.DataFrame) -> pd.DataFrame:
    """Promedio de unidades e ingresos por mes del año.

    Primero suma cada mes calendario y luego promedia entre años, para que
    los meses con más años de datos no pesen más.

    Args:
        ventas: Ventas filtradas.

    Returns:
        Tabla con ``mes`` (1-12), ``nombre`` y los promedios.
    """
    s = serie_mensual(ventas)
    s["mes"] = s.date_block_num % 12 + 1
    e = s.groupby("mes", as_index=False)[["unidades", "ingresos"]].mean()
    e["nombre"] = e.mes.map(lambda m: MESES_CORTOS[m - 1])
    return e


def tabla_detalle(ventas: pd.DataFrame) -> pd.DataFrame:
    """Ventas filtradas por mes, tienda y categoría con nombres en español.

    Args:
        ventas: Ventas filtradas.

    Returns:
        Tabla lista para mostrar.
    """
    t = ventas.groupby(
        ["date_block_num", "shop_id", "item_category_id"], as_index=False
    )[["unidades", "ingresos"]].sum()
    t.insert(1, "periodo", t.date_block_num.map(nombre_mes))
    t.insert(3, "tienda", t.shop_id.map(cargar_tiendas().nombre))
    t["categoria"] = t.item_category_id.map(cargar_categorias().nombre)
    t["ingresos"] = t.ingresos.round(0)
    columnas = [
        "periodo", "shop_id", "tienda", "item_category_id", "categoria",
        "unidades", "ingresos", "date_block_num",
    ]  # fmt: skip
    return t[columnas].sort_values(["date_block_num", "shop_id"])


# ----------------------------------------------------------------------------
# Predicción: valores típicos, historial y coherencia
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class ParTipico:
    """Combinación típica usada como valor inicial de los formularios.

    Attributes:
        shop_id: Tienda más frecuente.
        item_category_id: Categoría más frecuente.
        item_id: Producto más frecuente de esa categoría.
        date_block_num: Mes a pronosticar.
    """

    shop_id: int
    item_category_id: int
    item_id: int
    date_block_num: int


@st.cache_data
def par_tipico() -> ParTipico:
    """Calcula la combinación típica (valores más frecuentes).

    El mes inicial es noviembre 2015 (34), el mes objetivo del negocio.

    Returns:
        La combinación típica.
    """
    v = cargar_ventas()
    v = v[v.date_block_num == v.date_block_num.max()]
    tienda = int(v.shop_id.mode().iloc[0])
    categoria = int(v.item_category_id.mode().iloc[0])
    producto = int(v[v.item_category_id == categoria].item_id.mode().iloc[0])
    return ParTipico(tienda, categoria, producto, MES_PRONOSTICO)


@st.cache_data
def productos_de_categoria(categoria: int) -> list[int]:
    """IDs de los productos de una categoría.

    Args:
        categoria: ``item_category_id``.

    Returns:
        Lista ordenada de ``item_id``.
    """
    p = cargar_productos()
    return sorted(int(i) for i in p.index[p.item_category_id == categoria])


@st.cache_data
def producto_frecuente(categoria: int) -> int:
    """Producto más vendido de una categoría (o el primero si no hay).

    Args:
        categoria: ``item_category_id``.

    Returns:
        ``item_id`` sugerido.
    """
    v = cargar_ventas()
    v = v[v.item_category_id == categoria]
    if v.empty:
        return productos_de_categoria(categoria)[0]
    return int(v.groupby("item_id").unidades.sum().idxmax())


@st.cache_data
def tiendas_activas(mes: int) -> list[int]:
    """Tiendas con ventas en el mes anterior al que se predice.

    Una tienda sin ventas en ``mes - 1`` estaba cerrada o aún no abría:
    predecir para ella sería una combinación imposible.

    Args:
        mes: ``date_block_num`` a predecir.

    Returns:
        Lista ordenada de ``shop_id``.
    """
    v = cargar_ventas()
    activas = v[v.date_block_num == mes - 1].shop_id.unique()
    return sorted(int(t) for t in activas)


@st.cache_data(show_spinner=False)
def historial_par(tienda: int, producto: int, mes: int) -> dict:
    """Historial que el pipeline usa como lags (solo meses < ``mes``).

    El API calcula estos valores por su cuenta; la app los muestra para
    que el usuario entienda de dónde sale la predicción.

    Args:
        tienda: ``shop_id``.
        producto: ``item_id``.
        mes: ``date_block_num`` a predecir.

    Returns:
        Ventas del par en m-k (recortadas a [0, 20]), meses con ventas,
        primera venta y precio promedio histórico del producto.
    """
    v = cargar_ventas()
    previas = v[(v.item_id == producto) & (v.date_block_num < mes)]
    par = previas[previas.shop_id == tienda].set_index("date_block_num")
    lags = {
        k: float(min(max(par.unidades.get(mes - k, 0), 0), 20))
        for k in LAGS_PAR
    }
    precio = None
    if not previas.empty and previas.unidades.sum() > 0:
        precio = float(previas.ingresos.sum() / previas.unidades.sum())
    return {
        "lags": lags,
        "meses_con_ventas": int(len(par)),
        "primera_venta": (
            int(previas.date_block_num.min()) if len(previas) else None
        ),
        "precio_historico": precio,
    }


def validar_combinacion(
    tienda: int, categoria: int, producto: int, mes: int | None
) -> list[str]:
    """Revisa la coherencia de una combinación antes de llamar al API.

    El API no valida la coherencia entre columnas; la app evita aquí las
    combinaciones imposibles.

    Args:
        tienda: ``shop_id``.
        categoria: ``item_category_id`` elegido.
        producto: ``item_id``.
        mes: ``date_block_num`` o None (No disponible).

    Returns:
        Lista de problemas; vacía si la combinación es válida.
    """
    problemas = []
    productos = cargar_productos()
    if producto not in productos.index:
        problemas.append(f"El producto {producto} no existe en el catálogo.")
    elif int(productos.item_category_id[producto]) != categoria:
        problemas.append(
            f"El producto {producto} no pertenece a la categoría elegida."
        )
    mes_real = MES_PRONOSTICO if mes is None else mes
    if not MES_MIN_PREDICCION <= mes_real <= MES_PRONOSTICO:
        problemas.append(
            f"El mes debe estar entre {MES_MIN_PREDICCION} y {MES_PRONOSTICO}."
        )
    elif tienda not in tiendas_activas(mes_real):
        problemas.append(
            f"La tienda {tienda} no registró ventas en "
            f"{nombre_mes(mes_real - 1, corto=False)}: estaba cerrada o "
            "aún no abría."
        )
    return problemas
