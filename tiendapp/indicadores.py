"""Consulta y guarda una instantánea diaria de los indicadores."""
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.conf import settings

logger = logging.getLogger(__name__)

INDICADORES = {
    "dolar": ("Dólar observado", "CLP", "Monedas", "$"),
    "euro": ("Euro", "CLP", "Monedas", "€"),
    "uf": ("Unidad de fomento", "CLP", "Monedas", "UF"),
    "utm": ("Unidad tributaria mensual", "CLP", "Economía", "UTM"),
    "ipc": ("IPC", "%", "Economía", "%"),
    "imacec": ("Imacec", "%", "Economía", "IM"),
    "tpm": ("Tasa de política monetaria", "%", "Tasas", "TP"),
    "tasa_desempleo": ("Tasa de desempleo", "%", "Tasas", "TD"),
    "ivp": ("Índice de valor promedio", "CLP", "Economía", "IVP"),
    "bitcoin": ("Bitcoin", "USD", "Mercados", "₿"),
    "libra_cobre": ("Libra de cobre", "USD", "Mercados", "Cu"),
    "dolar_intercambio": ("Dólar de intercambio", "CLP", "Monedas", "$"),
}
CODIGOS_PUBLICOS = tuple(c for c in INDICADORES if c != "dolar_intercambio")


def consultar(codigo=""):
    """Consulta cada recurso como máximo una vez por día UTC tras una respuesta válida."""
    if codigo and codigo not in INDICADORES:
        return None, "sin_datos"
    carpeta = Path(settings.BASE_DIR) / ".cache" / "mindicador"
    archivo = carpeta / ((codigo or "actual") + ".json")
    hoy = datetime.now(timezone.utc).date().isoformat()
    anterior = None
    try:
        anterior = json.loads(archivo.read_text(encoding="utf-8"))
        if anterior.get("dia") == hoy:
            return anterior["datos"], "actual"
    except (OSError, ValueError, KeyError, TypeError):
        anterior = None
    try:
        url = "https://mindicador.cl/api" + ("/" + codigo if codigo else "")
        solicitud = Request(url, headers={"User-Agent": "EconomiaAlDia/1.0", "Accept": "application/json"})
        with urlopen(solicitud, timeout=8) as respuesta:
            datos = json.load(respuesta)
        if not isinstance(datos, dict) or (codigo and not isinstance(datos.get("serie"), list)):
            raise ValueError("Respuesta inesperada")
    except (URLError, OSError, ValueError, TimeoutError) as error:
        logger.warning("Mindicador no disponible: %s", type(error).__name__)
        return (anterior["datos"], "respaldo") if anterior and "datos" in anterior else (None, "sin_datos")
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        temporal = archivo.with_suffix("." + str(os.getpid()) + ".tmp")
        temporal.write_text(json.dumps({"dia": hoy, "datos": datos}, ensure_ascii=False), encoding="utf-8")
        temporal.replace(archivo)
    except OSError:
        logger.warning("No se pudo guardar la caché diaria")
    return datos, "actual"


def fecha_publicacion(valor):
    try:
        return datetime.fromisoformat(valor.replace("Z", "+00:00")).strftime("%d-%m-%Y")
    except (AttributeError, TypeError, ValueError):
        return "Sin fecha"


def numero(valor):
    if not isinstance(valor, (int, float)):
        return "—"
    return f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def ficha(codigo, dato):
    nombre, unidad, categoria, simbolo = INDICADORES[codigo]
    dato = dato if isinstance(dato, dict) else {}
    return {
        "codigo": codigo, "nombre": nombre, "unidad": unidad, "categoria": categoria,
        "simbolo": simbolo, "valor": numero(dato.get("valor")),
        "fecha": fecha_publicacion(dato.get("fecha")),
    }

