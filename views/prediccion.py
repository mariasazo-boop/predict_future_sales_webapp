"""Vista Predicción: una o varias combinaciones tienda-producto."""

import streamlit as st

from components.formularios import (
    agregar_par,
    formulario_una,
    matriz_varias,
    quitar_par,
)
from components.modales import modal_una, modal_varias
from core.config import MAX_PARES
from services.api import ErrorAPI, armar_fila, predecir_una, predecir_varias


def _mostrar_error(error: ErrorAPI) -> None:
    """Muestra un mensaje distinto según el tipo de error del API.

    Args:
        error: Error devuelto por el cliente del API.
    """
    iconos = {
        "conexion": ":material/cloud_off:",
        "timeout": ":material/timer_off:",
        "validacion": ":material/rule:",
        "sin_modelo": ":material/report:",
    }
    titulos = {
        "conexion": "El API no está corriendo",
        "timeout": "El API tardó demasiado",
        "validacion": "El API rechazó los datos",
        "sin_modelo": "El modelo no está cargado",
    }
    st.error(
        f"**{titulos.get(error.tipo, 'Error del API')}.** {error.mensaje}",
        icon=iconos.get(error.tipo, ":material/error:"),
    )


def _una() -> None:
    """Pestaña de una combinación."""
    combinacion = formulario_una()
    problemas = combinacion.problemas()
    for problema in problemas:
        st.warning(problema, icon=":material/block:")
    if st.button(
        "Predecir",
        type="primary",
        icon=":material/query_stats:",
        disabled=bool(problemas),
    ):
        fila = armar_fila(
            combinacion.tienda, combinacion.producto, combinacion.mes
        )
        try:
            with st.spinner("Consultando el API..."):
                resultado = predecir_una(fila)
        except ErrorAPI as error:
            _mostrar_error(error)
        else:
            modal_una(resultado, combinacion)


def _varias() -> None:
    """Pestaña de varias combinaciones (matriz variable x par)."""
    st.caption(
        "Cada columna es un par tienda-producto. Agregue hasta "
        f"{MAX_PARES} pares con +."
    )
    c1, c2, _ = st.columns([1, 1, 6])
    c1.button(
        "+",
        on_click=agregar_par,
        help="Agregar un par típico al final",
        disabled=st.session_state.get("n_pares", 1) >= MAX_PARES,
        width="stretch",
    )
    c2.button(
        "-",
        on_click=quitar_par,
        help="Quitar el último par",
        disabled=st.session_state.get("n_pares", 1) <= 1,
        width="stretch",
    )

    combinaciones = matriz_varias()
    problemas = [
        f"Par {i}: {p}"
        for i, c in enumerate(combinaciones, start=1)
        for p in c.problemas()
    ]
    for problema in problemas:
        st.warning(problema, icon=":material/block:")

    n = len(combinaciones)
    if st.button(
        f"Predecir {n} {'par' if n == 1 else 'pares'}",
        type="primary",
        icon=":material/query_stats:",
        disabled=bool(problemas),
    ):
        filas = [
            armar_fila(c.tienda, c.producto, c.mes) for c in combinaciones
        ]
        try:
            with st.spinner("Consultando el API..."):
                resultados = predecir_varias(filas)
        except ErrorAPI as error:
            _mostrar_error(error)
        else:
            modal_varias(resultados, combinaciones)


def mostrar() -> None:
    """Arma la pantalla de predicción (necesita el API corriendo)."""
    st.title(":material/online_prediction: Predicción de ventas")
    st.caption(
        "Estima las unidades que venderá un producto en una tienda en un "
        "mes (item_cnt_month), con el modelo XGBoost servido por el API."
    )
    tab_una, tab_varias = st.tabs(
        [":material/looks_one: Una combinación", ":material/apps: Varias"]
    )
    with tab_una:
        _una()
    with tab_varias:
        _varias()
