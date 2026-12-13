"""Tarjetas de KPIs del dashboard."""

import streamlit as st

from services.data import (
    Kpis,
    cargar_productos,
    cargar_tiendas,
    variacion,
)


def _numero(valor: float) -> str:
    """Formatea un número grande con sufijo (K, M).

    Args:
        valor: Número a formatear.

    Returns:
        Texto corto, p. ej. ``"3.6 M"``.
    """
    for limite, sufijo in ((1e9, "MM"), (1e6, "M"), (1e3, "K")):
        if abs(valor) >= limite:
            return f"{valor / limite:,.1f} {sufijo}"
    return f"{valor:,.0f}"


def _delta(valor: float, total: float, activos: bool) -> str | None:
    """Texto de variación contra el total, solo con filtros activos.

    Args:
        valor: Valor filtrado.
        total: Valor sin filtros.
        activos: Si hay filtros activos.

    Returns:
        Texto como ``"-62.5 % vs total"`` o None.
    """
    if not activos:
        return None
    pct = variacion(valor, total)
    return None if pct is None else f"{pct:+.1f} % vs total"


def dibujar_kpis(kpis: Kpis, totales: Kpis, filtros_activos: bool) -> None:
    """Dibuja cinco KPIs en una fila.

    Args:
        kpis: Indicadores de los datos filtrados.
        totales: Indicadores sin filtros (referencia).
        filtros_activos: Si se muestra la variación contra el total.
    """
    tiendas = cargar_tiendas()
    productos = cargar_productos()
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1, st.container(border=True):
        st.metric(
            "Unidades vendidas",
            _numero(kpis.unidades),
            _delta(kpis.unidades, totales.unidades, filtros_activos),
            delta_color="off",
        )
    with c2, st.container(border=True):
        st.metric(
            "Ingresos (RUB)",
            _numero(kpis.ingresos),
            _delta(kpis.ingresos, totales.ingresos, filtros_activos),
            delta_color="off",
        )
    with c3, st.container(border=True):
        st.metric(
            "Ventas mensuales promedio",
            _numero(kpis.promedio_mensual),
            _delta(
                kpis.promedio_mensual,
                totales.promedio_mensual,
                filtros_activos,
            ),
            delta_color="off",
            help="Unidades promedio por mes en el rango elegido.",
        )
    with c4, st.container(border=True):
        nombre = (
            tiendas.etiqueta.get(kpis.tienda_lider, "-")
            if kpis.tienda_lider is not None
            else "-"
        )
        st.metric(
            "Tienda con más ventas",
            f"Tienda {kpis.tienda_lider}",
            _delta(
                kpis.unidades_lider, totales.unidades_lider, filtros_activos
            ),
            delta_color="off",
            help=f"{nombre}: {_numero(kpis.unidades_lider)} unidades.",
        )
    with c5, st.container(border=True):
        nombre = (
            productos.etiqueta.get(kpis.producto_lider, "-")
            if kpis.producto_lider is not None
            else "-"
        )
        st.metric(
            "Producto con más ventas",
            f"Producto {kpis.producto_lider}",
            _delta(
                kpis.unidades_producto,
                totales.unidades_producto,
                filtros_activos,
            ),
            delta_color="off",
            help=f"{nombre}: {_numero(kpis.unidades_producto)} unidades.",
        )
