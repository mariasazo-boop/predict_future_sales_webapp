"""Modales con los resultados de las predicciones."""

import pandas as pd
import streamlit as st

from components.formularios import Combinacion
from services.api import formatear_fecha
from services.data import cargar_productos, cargar_tiendas, nombre_mes


@st.dialog("Resultado de la predicción", width="medium")
def modal_una(resultado: dict, combinacion: Combinacion) -> None:
    """Muestra la predicción de una combinación.

    Args:
        resultado: JSON de ``/predict_one_row``.
        combinacion: Combinación enviada.
    """
    tiendas, productos = cargar_tiendas(), cargar_productos()
    st.metric(
        f"Ventas estimadas · {nombre_mes(combinacion.mes_efectivo, False)}",
        f"{resultado['item_cnt_month']:.2f} unidades",
    )
    st.markdown(
        f"**Tienda:** {tiendas.etiqueta.get(combinacion.tienda)}  \n"
        f"**Producto:** {productos.etiqueta.get(combinacion.producto)}"
    )
    st.divider()
    c1, c2 = st.columns([1, 1.6])
    c1.markdown(
        f"**Fecha y hora**  \n{formatear_fecha(resultado['timestamp'])}"
    )
    c2.markdown(f"**UUID de la solicitud**  \n`{resultado['uuid']}`")


@st.dialog("Resultados de la predicción", width="large")
def modal_varias(
    resultados: list[dict], combinaciones: list[Combinacion]
) -> None:
    """Muestra una tabla con la predicción de cada par.

    Args:
        resultados: JSON de ``/predict_multiple_rows``.
        combinaciones: Pares enviados, en el mismo orden.
    """
    tiendas, productos = cargar_tiendas(), cargar_productos()
    filas = []
    for i, (r, c) in enumerate(
        zip(resultados, combinaciones, strict=True), start=1
    ):
        filas.append(
            {
                "Par": f"Par {i}",
                "Tienda": tiendas.etiqueta.get(c.tienda, c.tienda),
                "Producto": productos.etiqueta.get(c.producto, c.producto),
                "Mes": nombre_mes(c.mes_efectivo),
                "Predicción (unidades)": r["item_cnt_month"],
                "Fecha": formatear_fecha(r["timestamp"]),
                "UUID": r["uuid"],
                "Error": r["error"] or "",
            }
        )
    tabla = pd.DataFrame(filas)
    total = tabla["Predicción (unidades)"].sum(min_count=1)
    st.caption(
        f"{len(tabla)} pares · total estimado: "
        f"{0 if pd.isna(total) else total:.2f} unidades"
    )
    st.dataframe(
        tabla,
        hide_index=True,
        width="stretch",
        column_config={
            "Predicción (unidades)": st.column_config.NumberColumn(
                format="%.2f"
            ),
        },
    )
