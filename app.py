"""Entrada de la web app: configuración de página, menú y vista activa.

Ejecutar con::

    streamlit run app.py
"""

import streamlit as st

from components.menu import dibujar_menu
from core.config import TITULO_APP
from views import dashboard, prediccion

st.set_page_config(
    page_title=TITULO_APP,
    page_icon=":material/storefront:",
    layout="wide",
)

VISTAS = {"dashboard": dashboard.mostrar, "prediccion": prediccion.mostrar}

vista = dibujar_menu()
VISTAS[vista]()
