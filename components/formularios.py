"""Formularios de predicción: una combinación y matriz de varias.

Las entradas del modelo son ``shop_id``, ``item_id`` y ``date_block_num``.
Los lags (ventas previas) y el precio histórico los calcula el pipeline
dentro del API a partir del histórico; aquí solo se muestran como
referencia, calculados con los mismos datos.
"""

from dataclasses import dataclass

import streamlit as st

from components.graficas import grafica_historial
from core.config import (
    CODIGO_NO_DISPONIBLE,
    LAGS_PAR,
    MAX_PARES,
    MES_MIN_PREDICCION,
    MES_PRONOSTICO,
)
from services.data import (
    cargar_categorias,
    cargar_productos,
    cargar_tiendas,
    historial_par,
    nombre_mes,
    par_tipico,
    producto_frecuente,
    productos_de_categoria,
    tiendas_activas,
    validar_combinacion,
)

TEXTO_NO_DISPONIBLE = "No disponible (el API usa noviembre 2015)"


@dataclass
class Combinacion:
    """Valores elegidos para un par tienda-producto.

    Attributes:
        tienda: ``shop_id``.
        categoria: ``item_category_id`` (solo para filtrar productos).
        producto: ``item_id``.
        mes: ``date_block_num`` o ``"NA"`` si no está disponible.
    """

    tienda: int
    categoria: int
    producto: int
    mes: int | str

    @property
    def mes_efectivo(self) -> int:
        """Mes que usará el API (34 si el mes no está disponible)."""
        if self.mes == CODIGO_NO_DISPONIBLE:
            return MES_PRONOSTICO
        return int(self.mes)

    def problemas(self) -> list[str]:
        """Lista de incoherencias de la combinación (vacía si es válida)."""
        mes = None if self.mes == CODIGO_NO_DISPONIBLE else int(self.mes)
        return validar_combinacion(
            self.tienda, self.categoria, self.producto, mes
        )


# ----------------------------------------------------------------------------
# Estado de los widgets
# ----------------------------------------------------------------------------
def _iniciar(prefijo: str) -> None:
    """Carga la combinación típica en ``session_state`` si no existe.

    Args:
        prefijo: Prefijo de las llaves de los widgets.
    """
    tipico = par_tipico()
    valores = {
        "tienda": tipico.shop_id,
        "categoria": tipico.item_category_id,
        "producto": tipico.item_id,
        "mes": tipico.date_block_num,
        "mes_na": False,
    }
    for campo, valor in valores.items():
        st.session_state.setdefault(f"{prefijo}_{campo}", valor)


def _ajustar_coherencia(prefijo: str) -> tuple[list[int], list[int]]:
    """Corrige tienda y producto si dejaron de ser válidos.

    Se ejecuta antes de dibujar los widgets: si cambió el mes, la tienda
    debe seguir activa; si cambió la categoría, el producto debe ser de
    esa categoría.

    Args:
        prefijo: Prefijo de las llaves de los widgets.

    Returns:
        Opciones válidas de tienda y de producto.
    """
    estado = st.session_state
    mes = (
        MES_PRONOSTICO
        if estado[f"{prefijo}_mes_na"]
        else int(estado[f"{prefijo}_mes"])
    )
    opciones_tienda = tiendas_activas(mes)
    if estado[f"{prefijo}_tienda"] not in opciones_tienda:
        tipica = par_tipico().shop_id
        estado[f"{prefijo}_tienda"] = (
            tipica if tipica in opciones_tienda else opciones_tienda[0]
        )
    categoria = int(estado[f"{prefijo}_categoria"])
    opciones_producto = productos_de_categoria(categoria)
    if estado[f"{prefijo}_producto"] not in opciones_producto:
        estado[f"{prefijo}_producto"] = producto_frecuente(categoria)
    return opciones_tienda, opciones_producto


def _leer(prefijo: str) -> Combinacion:
    """Lee la combinación actual desde ``session_state``.

    Args:
        prefijo: Prefijo de las llaves de los widgets.

    Returns:
        La combinación elegida.
    """
    estado = st.session_state
    mes = (
        CODIGO_NO_DISPONIBLE
        if estado[f"{prefijo}_mes_na"]
        else int(estado[f"{prefijo}_mes"])
    )
    return Combinacion(
        tienda=int(estado[f"{prefijo}_tienda"]),
        categoria=int(estado[f"{prefijo}_categoria"]),
        producto=int(estado[f"{prefijo}_producto"]),
        mes=mes,
    )


# ----------------------------------------------------------------------------
# Widgets individuales
# ----------------------------------------------------------------------------
def _widget_tienda(prefijo: str, opciones: list[int], **kw: object) -> None:
    """Lista desplegable con búsqueda de tiendas (muestra nombre)."""
    tiendas = cargar_tiendas()
    st.selectbox(
        "Tienda",
        options=opciones,
        format_func=lambda t: tiendas.etiqueta.get(t, str(t)),
        key=f"{prefijo}_tienda",
        help="Solo tiendas con ventas en el mes anterior al elegido.",
        **kw,
    )


def _widget_categoria(prefijo: str, **kw: object) -> None:
    """Lista desplegable con búsqueda de categorías en español."""
    categorias = cargar_categorias()
    st.selectbox(
        "Categoría del producto",
        options=list(categorias.index),
        format_func=lambda c: categorias.etiqueta[c],
        key=f"{prefijo}_categoria",
        help="Filtra la lista de productos para evitar combinaciones "
        "imposibles.",
        **kw,
    )


def _widget_producto(prefijo: str, opciones: list[int], **kw: object) -> None:
    """Lista desplegable con búsqueda de productos (muestra nombre)."""
    productos = cargar_productos()
    st.selectbox(
        "Producto",
        options=opciones,
        format_func=lambda p: productos.etiqueta.get(p, str(p)),
        key=f"{prefijo}_producto",
        **kw,
    )


def _widget_mes(prefijo: str, **kw: object) -> None:
    """Campo numérico con flechas para el mes y opción No disponible."""
    st.number_input(
        "Mes a predecir (date_block_num)",
        min_value=MES_MIN_PREDICCION,
        max_value=MES_PRONOSTICO,
        step=1,
        key=f"{prefijo}_mes",
        disabled=st.session_state[f"{prefijo}_mes_na"],
        help="0 = enero 2013 … 33 = octubre 2015, 34 = noviembre 2015. "
        "Desde el mes 12 hay historia suficiente para todos los lags.",
        **kw,
    )


# ----------------------------------------------------------------------------
# Formulario de una combinación
# ----------------------------------------------------------------------------
def formulario_una() -> Combinacion:
    """Dibuja el formulario de una combinación en secciones plegables.

    Returns:
        La combinación elegida.
    """
    prefijo = "una"
    _iniciar(prefijo)
    opciones_tienda, opciones_producto = _ajustar_coherencia(prefijo)

    with st.expander(":material/storefront: Tienda y producto", True):
        c1, c2 = st.columns(2)
        with c1:
            _widget_tienda(prefijo, opciones_tienda)
        with c2:
            _widget_categoria(prefijo)
        _widget_producto(prefijo, opciones_producto)

    with st.expander(":material/calendar_month: Mes a predecir", True):
        c1, c2 = st.columns([1, 1])
        with c1:
            _widget_mes(prefijo)
        with c2:
            st.write("")
            st.checkbox(TEXTO_NO_DISPONIBLE, key=f"{prefijo}_mes_na")
        combinacion = _leer(prefijo)
        st.caption(
            f"Se predicen las ventas de "
            f"**{nombre_mes(combinacion.mes_efectivo, corto=False)}**."
        )

    historial = historial_par(
        combinacion.tienda, combinacion.producto, combinacion.mes_efectivo
    )
    with st.expander(
        ":material/history: Historial de ventas (calculado)", True
    ):
        st.caption(
            "El modelo usa como variables las ventas de meses anteriores. "
            "El API las calcula solo a partir del histórico; aquí se "
            "muestran las del par elegido como referencia."
        )
        c1, c2 = st.columns([2, 1])
        with c1:
            st.plotly_chart(
                grafica_historial(
                    historial["lags"],
                    nombre_mes(combinacion.mes_efectivo),
                ),
                width="stretch",
                config={"displayModeBar": False},
            )
        with c2:
            ultimos = [historial["lags"][k] for k in (1, 2, 3)]
            st.metric("Promedio últimos 3 meses", f"{sum(ultimos) / 3:.1f}")
            st.metric(
                "Meses con ventas del par", historial["meses_con_ventas"]
            )
            primera = historial["primera_venta"]
            st.metric(
                "Primera venta del producto",
                nombre_mes(primera) if primera is not None else "Nunca",
            )

    with st.expander(":material/payments: Precio", False):
        precio = historial["precio_historico"]
        if precio is None:
            st.info(
                "Precio histórico: **No disponible**. El producto no tiene "
                "ventas previas; el API lo imputa con la mediana de su "
                "categoría."
            )
        else:
            st.metric("Precio promedio histórico (RUB)", f"{precio:,.2f}")
    return combinacion


# ----------------------------------------------------------------------------
# Matriz de varias combinaciones
# ----------------------------------------------------------------------------
def _prefijo_par(i: int) -> str:
    """Prefijo de las llaves del par ``i`` (desde 0)."""
    return f"par{i}"


def iniciar_pares() -> None:
    """Crea el estado de la matriz con un par típico si no existe."""
    st.session_state.setdefault("n_pares", 1)
    for i in range(st.session_state.n_pares):
        _iniciar(_prefijo_par(i))


def agregar_par() -> None:
    """Agrega un par típico al final (máximo ``MAX_PARES``)."""
    if st.session_state.n_pares < MAX_PARES:
        st.session_state.n_pares += 1
        _iniciar(_prefijo_par(st.session_state.n_pares - 1))


def quitar_par() -> None:
    """Quita el último par (mínimo uno) y borra su estado."""
    if st.session_state.n_pares > 1:
        st.session_state.n_pares -= 1
        prefijo = _prefijo_par(st.session_state.n_pares)
        for llave in [k for k in st.session_state if k.startswith(prefijo)]:
            del st.session_state[llave]


def _fila(etiqueta: str, n: int) -> list:
    """Crea una fila de la matriz: etiqueta + una columna por par.

    Args:
        etiqueta: Nombre de la variable.
        n: Número de pares.

    Returns:
        Columnas de los pares.
    """
    columnas = st.columns([1.1] + [1] * n, vertical_alignment="center")
    columnas[0].markdown(f"**{etiqueta}**")
    return columnas[1:]


def matriz_varias() -> list[Combinacion]:
    """Dibuja la matriz variable x par con secciones plegables.

    Returns:
        Las combinaciones, una por par.
    """
    iniciar_pares()
    n = st.session_state.n_pares
    opciones = [_ajustar_coherencia(_prefijo_par(i)) for i in range(n)]
    oculto = {"label_visibility": "collapsed"}

    for col, i in zip(_fila("Variable", n), range(n), strict=True):
        col.markdown(f"**Par {i + 1}**")

    with st.expander(":material/storefront: Tienda y producto", True):
        for col, i in zip(_fila("Tienda", n), range(n), strict=True):
            with col:
                _widget_tienda(_prefijo_par(i), opciones[i][0], **oculto)
        for col, i in zip(_fila("Categoría", n), range(n), strict=True):
            with col:
                _widget_categoria(_prefijo_par(i), **oculto)
        for col, i in zip(_fila("Producto", n), range(n), strict=True):
            with col:
                _widget_producto(_prefijo_par(i), opciones[i][1], **oculto)

    with st.expander(":material/calendar_month: Mes a predecir", True):
        for col, i in zip(_fila("Mes (índice)", n), range(n), strict=True):
            with col:
                _widget_mes(_prefijo_par(i), **oculto)
        for col, i in zip(_fila("No disponible", n), range(n), strict=True):
            with col:
                st.checkbox(
                    "No disponible",
                    key=f"{_prefijo_par(i)}_mes_na",
                    **oculto,
                )
        combinaciones = [_leer(_prefijo_par(i)) for i in range(n)]
        for col, comb in zip(_fila("Mes", n), combinaciones, strict=True):
            col.caption(nombre_mes(comb.mes_efectivo))

    with st.expander(
        ":material/history: Historial de ventas (calculado)", False
    ):
        historiales = [
            historial_par(c.tienda, c.producto, c.mes_efectivo)
            for c in combinaciones
        ]
        for k in LAGS_PAR:
            for col, h in zip(
                _fila(f"Ventas m-{k}", n), historiales, strict=True
            ):
                col.write(f"{h['lags'][k]:.0f}")

    with st.expander(":material/payments: Precio", False):
        for col, h in zip(
            _fila("Precio histórico", n), historiales, strict=True
        ):
            precio = h["precio_historico"]
            col.write("No disponible" if precio is None else f"{precio:,.0f}")
    return combinaciones
