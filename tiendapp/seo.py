import hashlib
import json
import os
from pathlib import Path

from django.urls import Resolver404, resolve

from .indicadores import INDICADORES

RAIZ = Path(__file__).resolve().parent.parent
ASSET_VERSION = hashlib.sha256(
    (RAIZ / "static/css/indicadores.css").read_bytes()
    + (RAIZ / "static/js/grafico.js").read_bytes()
).hexdigest()[:12]

SITE_URL = os.environ.get("SITE_URL", "https://economialdia.galindezdev.lat").rstrip("/")


def contexto(request):
    titulo = "Economía al Día | Indicadores económicos"
    descripcion = "Indicadores económicos de Chile con valores publicados, gráficos e históricos de dólar, UF, tasas y mercados."
    try:
        ruta = resolve(request.path)
        if ruta.url_name == "detalle":
            nombre = INDICADORES.get(ruta.kwargs.get("codigo"), ("Indicador",))[0]
            titulo = nombre + " | Economía al Día"
            descripcion = "Consulta el último valor publicado de " + nombre + " y su evolución histórica en Chile."
        elif ruta.url_name in ("privacidad", "cookies", "terminos"):
            nombre = {"privacidad": "Política de privacidad", "cookies": "Cookies", "terminos": "Condiciones de uso"}[ruta.url_name]
            titulo = nombre + " | Economía al Día"
            descripcion = "Información legal y tratamiento de datos en Economía al Día, proyecto de Orbynex Digital."
        elif ruta.url_name in ("metodologia", "estado_servicio"):
            titulo = ("Metodología" if ruta.url_name == "metodologia" else "Estado del servicio") + " | Economía al Día"
            descripcion = "Información sobre las fuentes y la actualización de Economía al Día."
        elif ruta.url_name == "categoria":
            nombre = ruta.kwargs.get("slug", "").capitalize()
            titulo = nombre + " | Economía al Día"
            descripcion = "Consulta los indicadores de " + nombre.lower() + " en Chile."
    except Resolver404:
        pass
    canonical = SITE_URL + request.path
    estructura = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": titulo,
        "description": descripcion,
        "url": canonical,
        "publisher": {"@type": "Organization", "name": "Orbynex Digital", "url": "https://orbynexdigital.cl/"},
    }
    return {
        "asset_version": ASSET_VERSION, "titulo": titulo, "descripcion": descripcion, "canonical_url": canonical,
        "seo_json": json.dumps(estructura, ensure_ascii=False).replace("<", "\\u003c"),
    }

