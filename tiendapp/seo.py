import json
import os

from django.urls import Resolver404, resolve

from .indicadores import INDICADORES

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
        "titulo": titulo, "descripcion": descripcion, "canonical_url": canonical,
        "seo_json": json.dumps(estructura, ensure_ascii=False).replace("<", "\\u003c"),
    }

