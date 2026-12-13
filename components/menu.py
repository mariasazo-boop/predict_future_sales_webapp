"""Menú de navegación en la barra lateral, con una tarjeta por sección."""

import streamlit as st

from core.config import API_URL, MENU, TITULO_APP
from services.api import api_activo


def dibujar_menu() -> str:
    """Dibuja el menú lateral y devuelve la sección elegida.

    Returns:
        Clave de la vista activa (``dashboard`` o ``prediccion``).
    """
    if "vista" not in st.session_state:
        st.session_state.vista = "dashboard"

    st.sidebar.title(TITULO_APP)
    st.sidebar.caption("Predict Future Sales · Proyecto #3")

    for clave, seccion in MENU.items():
        activa = st.session_state.vista == clave
        with st.sidebar.container(border=True):
            st.markdown(f"#### {seccion['icono']} {seccion['nombre']}")
            st.caption(seccion["frase"])
            if st.button(
                "Sección actual" if activa else "Abrir",
                key=f"menu_{clave}",
                type="primary" if activa else "secondary",
                disabled=activa,
                width="stretch",
            ):
                st.session_state.vista = clave
                st.rerun()

    st.sidebar.divider()
    if api_activo():
        st.sidebar.success("API conectado", icon=":material/check_circle:")
    else:
        st.sidebar.warning(
            "API no disponible: la Predicción no funcionará hasta "
            "iniciarlo. El Dashboard sí funciona.",
            icon=":material/cloud_off:",
        )
    st.sidebar.caption(f"URL del API: `{API_URL}`")
    return st.session_state.vista
