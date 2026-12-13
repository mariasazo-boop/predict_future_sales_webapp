"""Vista Dashboard: analítica de las ventas históricas."""

import streamlit as st

from components.filtros import dibujar_filtros
from components.graficas import (
    grafica_categorias,
    grafica_estacionalidad,
    grafica_evolucion,
    grafica_heatmap,
    grafica_productos,
    grafica_tiendas,
)
from components.kpis import dibujar_kpis
from core.config import COLUMNAS
from services.data import (
    calcular_kpis,
    estacionalidad,
    filtrar,
    kpis_totales,
    matriz_tienda_mes,
    meses_disponibles,
    serie_mensual,
    tabla_detalle,
    top_productos,
    ventas_por_categoria,
    ventas_por_tienda,
)


def mostrar() -> None:
    """Arma la pantalla del dashboard (no necesita el API)."""
    st.title(":material/monitoring: Dashboard de ventas")
    st.caption(
        "Ventas mensuales de 1C Company (enero 2013 - octubre 2015), "
        "limpias con las reglas del EDA."
    )

    filtros = dibujar_filtros()
    ventas = filtrar(filtros)
    if ventas.empty:
        st.warning("No hay ventas con los filtros elegidos.")
        return

    activos = filtros.activos(meses_disponibles())
    dibujar_kpis(calcular_kpis(ventas), kpis_totales(), activos)
    if activos:
        st.caption("La variación de cada KPI se compara contra el total.")

    grafica_evolucion(serie_mensual(ventas))
    grafica_tiendas(ventas_por_tienda(ventas))
    grafica_categorias(ventas_por_categoria(ventas))
    grafica_productos(top_productos(ventas))
    grafica_heatmap(matriz_tienda_mes(ventas))
    grafica_estacionalidad(estacionalidad(ventas))

    with st.expander(":material/table: Datos filtrados", expanded=False):
        detalle = tabla_detalle(ventas).rename(columns=COLUMNAS)
        st.caption(
            f"{len(detalle):,} filas (mes x tienda x categoría). "
            "Los nombres de tienda vienen en ruso, junto con su ID."
        )
        st.dataframe(detalle, hide_index=True, width="stretch")
