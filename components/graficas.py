"""Gráficas de Plotly del dashboard; la paleta sigue al tema activo."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from components.tema import paleta

FUENTE = "Source Sans Pro, sans-serif"


def _estilo(fig: go.Figure, alto: int) -> go.Figure:
    """Aplica fondo transparente, tipografía y rejilla del tema.

    Args:
        fig: Figura a estilizar.
        alto: Alto en píxeles.

    Returns:
        La misma figura.
    """
    p = paleta()
    fig.update_layout(
        height=alto,
        margin={"l": 10, "r": 10, "t": 40, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": FUENTE, "color": p["texto"], "size": 13},
        hoverlabel={"font": {"family": FUENTE}},
        showlegend=False,
    )
    fig.update_xaxes(
        gridcolor=p["rejilla"],
        linecolor=p["rejilla"],
        zerolinecolor=p["rejilla"],
    )
    fig.update_yaxes(
        gridcolor=p["rejilla"],
        linecolor=p["rejilla"],
        zerolinecolor=p["rejilla"],
    )
    return fig


def _mostrar(fig: go.Figure, titulo: str, nota: str) -> None:
    """Muestra una gráfica a todo el ancho con su título y una nota.

    Args:
        fig: Figura de Plotly.
        titulo: Título de la sección.
        nota: Frase de interpretación (hallazgo del EDA).
    """
    st.subheader(titulo)
    st.caption(nota)
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


def grafica_evolucion(serie: pd.DataFrame) -> None:
    """Serie de tiempo mensual: unidades e ingresos en dos paneles.

    Args:
        serie: Salida de ``serie_mensual``.
    """
    p = paleta()
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=("Unidades vendidas", "Ingresos (RUB)"),
    )
    fig.add_trace(
        go.Scatter(
            x=serie.periodo,
            y=serie.unidades,
            mode="lines+markers",
            line={"color": p["primario"], "width": 2.5},
            hovertemplate="%{x|%b %Y}<br>%{y:,.0f} unidades<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=serie.periodo,
            y=serie.ingresos,
            mode="lines+markers",
            line={"color": p["secundario"], "width": 2.5},
            hovertemplate="%{x|%b %Y}<br>%{y:,.0f} RUB<extra></extra>",
        ),
        row=2,
        col=1,
    )
    _mostrar(
        _estilo(fig, 520),
        "1. Evolución mensual de las ventas",
        "Tendencia descendente de unidades con picos en diciembre; los "
        "ingresos caen menos porque el precio promedio sube.",
    )


def grafica_tiendas(datos: pd.DataFrame) -> None:
    """Barras horizontales de unidades por tienda, ordenadas.

    Args:
        datos: Salida de ``ventas_por_tienda``.
    """
    p = paleta()
    d = datos.sort_values("unidades")
    fig = go.Figure(
        go.Bar(
            x=d.unidades,
            y=d.tienda,
            orientation="h",
            marker_color=p["primario"],
            hovertemplate="%{y}<br>%{x:,.0f} unidades<extra></extra>",
        )
    )
    fig.update_xaxes(title="Unidades vendidas")
    _mostrar(
        _estilo(fig, max(380, 22 * len(d) + 80)),
        "2. Ventas por tienda",
        "En el histórico completo lideran centros comerciales de Moscú y "
        "Khimki; la tienda más grande vende cerca del 8.5 % del total.",
    )


def grafica_categorias(datos: pd.DataFrame, n: int = 20) -> None:
    """Barras de las categorías con más unidades.

    Args:
        datos: Salida de ``ventas_por_categoria``.
        n: Número de categorías a mostrar.
    """
    p = paleta()
    d = datos.head(n).sort_values("unidades")
    fig = go.Figure(
        go.Bar(
            x=d.unidades,
            y=d.categoria,
            orientation="h",
            marker_color=p["secundario"],
            hovertemplate="%{y}<br>%{x:,.0f} unidades<extra></extra>",
        )
    )
    fig.update_xaxes(title="Unidades vendidas")
    _mostrar(
        _estilo(fig, max(360, 24 * len(d) + 80)),
        f"3a. Ventas por categoría (top {n})",
        "En el histórico completo, cine en DVD, juegos de PC y música en "
        "CD son las categorías con más unidades.",
    )


def grafica_productos(datos: pd.DataFrame) -> None:
    """Barras de los productos más vendidos.

    Args:
        datos: Salida de ``top_productos``.
    """
    p = paleta()
    d = datos.sort_values("unidades")
    fig = go.Figure(
        go.Bar(
            x=d.unidades,
            y=d.producto.str.slice(0, 60),
            orientation="h",
            marker_color=p["acento"],
            customdata=d.categoria,
            hovertemplate=(
                "%{y}<br>%{customdata}<br>%{x:,.0f} unidades<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(title="Unidades vendidas")
    _mostrar(
        _estilo(fig, max(360, 26 * len(d) + 80)),
        f"3b. Productos más vendidos (top {len(d)})",
        "La bolsa de marca 1C (se entrega con las compras) domina por "
        "mucho; le siguen lanzamientos como GTA V y Diablo III.",
    )


def grafica_heatmap(matriz: pd.DataFrame) -> None:
    """Heatmap de unidades por tienda y mes.

    Args:
        matriz: Salida de ``matriz_tienda_mes``.
    """
    p = paleta()
    fig = go.Figure(
        go.Heatmap(
            z=matriz.values,
            x=list(matriz.columns),
            y=list(matriz.index),
            colorscale=p["escala"],
            colorbar={"title": "Unidades"},
            hovertemplate="%{y}<br>%{x}: %{z:,.0f} unidades<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    _mostrar(
        _estilo(fig, max(420, 20 * len(matriz) + 100)),
        "4. Heatmap de ventas por tienda y mes",
        "Las celdas vacías son meses en que la tienda no vendió (cerrada o "
        "aún sin abrir); diciembre resalta en casi todas.",
    )


def grafica_estacionalidad(datos: pd.DataFrame) -> None:
    """Promedio por mes del año, unidades e ingresos en dos paneles.

    Args:
        datos: Salida de ``estacionalidad``.
    """
    p = paleta()
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=("Unidades promedio", "Ingresos promedio (RUB)"),
    )
    fig.add_trace(
        go.Bar(
            x=datos.nombre,
            y=datos.unidades,
            marker_color=p["primario"],
            hovertemplate="%{x}<br>%{y:,.0f} unidades<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=datos.nombre,
            y=datos.ingresos,
            marker_color=p["secundario"],
            hovertemplate="%{x}<br>%{y:,.0f} RUB<extra></extra>",
        ),
        row=1,
        col=2,
    )
    _mostrar(
        _estilo(fig, 400),
        "5. Estacionalidad: promedio por mes del año",
        "Diciembre es el mes más fuerte y noviembre (el mes a "
        "pronosticar) el segundo en ingresos: inicia la temporada alta.",
    )


def grafica_historial(lags: dict[int, float], mes: str) -> go.Figure:
    """Barras pequeñas con las ventas del par en los meses previos.

    Args:
        lags: Ventas del par por desfase ``{k: unidades}``.
        mes: Nombre del mes a predecir.

    Returns:
        Figura lista para ``st.plotly_chart``.
    """
    p = paleta()
    fig = go.Figure(
        go.Bar(
            x=[f"m-{k}" for k in lags],
            y=list(lags.values()),
            marker_color=p["primario"],
            hovertemplate="%{x}: %{y:.0f} unidades<extra></extra>",
        )
    )
    fig.update_layout(title={"text": f"Ventas del par antes de {mes}"})
    fig.update_yaxes(title="Unidades", rangemode="tozero")
    return _estilo(fig, 260)
