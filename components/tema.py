"""Paleta de colores según el tema activo (claro u oscuro)."""

import streamlit as st

from core.config import PALETAS


def tema_activo() -> str:
    """Devuelve ``"light"`` o ``"dark"`` según el tema del navegador.

    Returns:
        Nombre del tema activo; ``"light"`` si no se puede detectar.
    """
    tipo = getattr(getattr(st.context, "theme", None), "type", None)
    return tipo if tipo in PALETAS else "light"


def paleta() -> dict:
    """Devuelve la paleta de colores del tema activo.

    Returns:
        Diccionario de colores (primario, secundario, rejilla, escala...).
    """
    return PALETAS[tema_activo()]
