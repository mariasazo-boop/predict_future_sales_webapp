"""Fila horizontal de filtros del dashboard."""

import streamlit as st

from services.data import (
    Filtros,
    cargar_categorias,
    cargar_tiendas,
    meses_disponibles,
    nombre_mes,
)


def dibujar_filtros() -> Filtros:
    """Dibuja los filtros de tienda, categoría y rango de meses.

    Returns:
        La selección del usuario.
    """
    tiendas = cargar_tiendas()
    categorias = cargar_categorias()
    meses = meses_disponibles()

    col_tienda, col_categoria, col_fechas = st.columns([1, 1, 1.2])
    with col_tienda:
        sel_tiendas = st.multiselect(
            "Tienda",
            options=list(tiendas.index),
            format_func=lambda t: tiendas.etiqueta[t],
            placeholder="Todas las tiendas",
        )
    with col_categoria:
        sel_categorias = st.multiselect(
            "Categoría de producto",
            options=list(categorias.index),
            format_func=lambda c: categorias.etiqueta[c],
            placeholder="Todas las categorías",
        )
    with col_fechas:
        inicio, fin = st.select_slider(
            "Rango de meses",
            options=meses,
            value=(meses[0], meses[-1]),
            format_func=nombre_mes,
        )
    return Filtros(
        tiendas=tuple(int(t) for t in sel_tiendas),
        categorias=tuple(int(c) for c in sel_categorias),
        mes_inicio=int(inicio),
        mes_fin=int(fin),
    )
