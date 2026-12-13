"""Cliente HTTP del API de predicción y manejo de errores.

Esta capa no dibuja nada: devuelve datos o lanza ``ErrorAPI`` con un
mensaje en español que la vista muestra al usuario.
"""

from datetime import datetime
from typing import Any

import requests

from core.config import (
    API_URL,
    CODIGO_NO_DISPONIBLE,
    TIMEOUT_CONEXION,
    TIMEOUT_RESPUESTA,
    TIMEOUT_SALUD,
)

FORMATO_API = "%Y-%m-%d %H:%M:%S"
FORMATO_PANTALLA = "%d/%m/%Y - %H:%M:%S"


class ErrorAPI(Exception):
    """Error al consultar el API, con un tipo y un mensaje para el usuario.

    Attributes:
        tipo: ``conexion``, ``timeout``, ``validacion``, ``sin_modelo`` o
            ``servidor``.
        mensaje: Texto en español para mostrar.
    """

    def __init__(self, tipo: str, mensaje: str) -> None:
        """Crea el error.

        Args:
            tipo: Categoría del error.
            mensaje: Texto en español para mostrar.
        """
        super().__init__(mensaje)
        self.tipo = tipo
        self.mensaje = mensaje


def armar_fila(tienda: Any, producto: Any, mes: Any) -> dict[str, int | None]:
    """Arma el JSON de una fila con tipos nativos de Python.

    Convierte ``numpy.int64`` a ``int`` y el código ``"NA"`` a null.

    Args:
        tienda: ``shop_id``.
        producto: ``item_id``.
        mes: ``date_block_num``, None o ``"NA"``.

    Returns:
        Diccionario serializable con las columnas del pipeline.
    """

    def entero(valor: Any) -> int | None:
        if valor is None or valor == CODIGO_NO_DISPONIBLE:
            return None
        return int(valor)

    return {
        "shop_id": entero(tienda),
        "item_id": entero(producto),
        "date_block_num": entero(mes),
    }


def formatear_fecha(timestamp: str) -> str:
    """Convierte ``YYYY-MM-DD HH:MM:SS`` en ``dd/mm/aaaa - HH:mm:ss``.

    Args:
        timestamp: Fecha devuelta por el API.

    Returns:
        Fecha para mostrar; el texto original si no tiene el formato.
    """
    try:
        fecha = datetime.strptime(timestamp, FORMATO_API)
    except (TypeError, ValueError):
        return str(timestamp)
    return fecha.strftime(FORMATO_PANTALLA)


def _detalle_422(respuesta: requests.Response) -> str:
    """Extrae la causa de un 422 como texto legible.

    Args:
        respuesta: Respuesta 422 del API.

    Returns:
        Causas unidas en una línea.
    """
    try:
        detalle = respuesta.json().get("detail")
    except ValueError:
        return respuesta.text
    if isinstance(detalle, list):
        partes = []
        for d in detalle:
            columna = ".".join(str(p) for p in d.get("loc", []))
            partes.append(
                f"{columna}: {d.get('msg')}" if columna else d["msg"]
            )
        return "; ".join(partes)
    return str(detalle)


def _post(ruta: str, cuerpo: Any) -> Any:
    """Envía un POST al API y traduce los errores.

    Args:
        ruta: Endpoint, p. ej. ``/predict_one_row``.
        cuerpo: JSON a enviar.

    Returns:
        El JSON de la respuesta.

    Raises:
        ErrorAPI: Si el API no responde, tarda demasiado o rechaza datos.
    """
    url = f"{API_URL}{ruta}"
    try:
        respuesta = requests.post(
            url, json=cuerpo, timeout=(TIMEOUT_CONEXION, TIMEOUT_RESPUESTA)
        )
    except requests.exceptions.ConnectTimeout as error:
        raise ErrorAPI(
            "conexion",
            f"No se pudo conectar con el API en {API_URL}. Verifique que "
            "esté corriendo (uvicorn app.main:app).",
        ) from error
    except requests.exceptions.Timeout as error:
        raise ErrorAPI(
            "timeout",
            f"El API tardó más de {TIMEOUT_RESPUESTA} s en responder. "
            "Intente de nuevo o con menos pares.",
        ) from error
    except requests.exceptions.ConnectionError as error:
        raise ErrorAPI(
            "conexion",
            f"El API no está corriendo en {API_URL}. Inícielo con "
            "'uvicorn app.main:app' y vuelva a intentar.",
        ) from error

    if respuesta.status_code == 422:
        raise ErrorAPI(
            "validacion",
            f"El API rechazó los datos (422): {_detalle_422(respuesta)}",
        )
    if respuesta.status_code == 503:
        raise ErrorAPI(
            "sin_modelo",
            "El API está activo pero el modelo no se cargó (503). "
            "Revise logs/api.log en el repositorio del API.",
        )
    if respuesta.status_code >= 400:
        raise ErrorAPI(
            "servidor",
            f"El API respondió con error {respuesta.status_code}: "
            f"{respuesta.text[:300]}",
        )
    return respuesta.json()


def predecir_una(fila: dict[str, int | None]) -> dict[str, Any]:
    """Llama a ``/predict_one_row``.

    Args:
        fila: Columnas del pipeline.

    Returns:
        JSON con ``uuid``, ``item_cnt_month`` y ``timestamp``.
    """
    return _post("/predict_one_row", fila)


def predecir_varias(
    filas: list[dict[str, int | None]],
) -> list[dict[str, Any]]:
    """Llama a ``/predict_multiple_rows``.

    Args:
        filas: Lista de 1 a 1,000 filas.

    Returns:
        Un resultado por fila, en el mismo orden.
    """
    return _post("/predict_multiple_rows", filas)


def api_activo() -> bool:
    """Consulta ``/health`` para saber si el API y el modelo están listos.

    Returns:
        True si el API respondió 200 con el modelo cargado.
    """
    try:
        r = requests.get(f"{API_URL}/health", timeout=TIMEOUT_SALUD)
    except requests.exceptions.RequestException:
        return False
    return r.status_code == 200 and r.json().get("modelo_cargado", False)
