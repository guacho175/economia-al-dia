"""Genera las plantillas HTML y los recursos para el Worker."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")

import django
django.setup()

from django.template.loader import render_to_string
from django.test import RequestFactory
from django.urls import reverse
from tiendapp.indicadores import CODIGOS_PUBLICOS, ficha
from tiendapp.seo import SITE_URL
from tiendapp.views import SLUGS

salida = ROOT / ".build"
salida.mkdir(exist_ok=True)
fabrica = RequestFactory()
host = urlparse(SITE_URL).netloc
from django.conf import settings
settings.ALLOWED_HOSTS.append(host)


def solicitud(ruta):
    return fabrica.get(ruta, secure=True, HTTP_HOST=host)


def pagina(template, ruta, contexto):
    return render_to_string(template, contexto, request=solicitud(ruta))


def tarjeta(codigo):
    item = ficha(codigo, {})
    item.update(valor="__VALOR_" + codigo + "__", fecha="__FECHA_" + codigo + "__")
    return item


paginas = {}
for slug, nombre in [(None, None), *SLUGS.items()]:
    ruta = reverse("categoria", args=[slug]) if slug else reverse("inicio")
    fichas = [tarjeta(c) for c in CODIGOS_PUBLICOS
              if not nombre or tarjeta(c)["categoria"] == nombre]
    paginas[ruta] = pagina("tiendapp/dashboard.html", ruta, {
        "fichas": fichas, "seleccion": nombre, "aviso_marcador": "__ESTADO__",
    })

for codigo in CODIGOS_PUBLICOS:
    ruta = reverse("detalle", args=[codigo])
    actual = tarjeta(codigo)
    actual.update(valor="__VALOR__", fecha="__FECHA__")
    paginas[ruta] = pagina("tiendapp/detalle.html", ruta, {
        "actual": actual, "puntos": "__PUNTOS__", "grafico": "__GRAFICO__",
        "filas": [{"fecha": "__FILA_FECHA__", "valor": "__FILA_VALOR__"}],
        "aviso_marcador": "__ESTADO__",
    })

for nombre, template, contexto in [
    ("privacidad", "tiendapp/privacidad.html", {}),
    ("cookies", "tiendapp/cookies.html", {}),
    ("terminos", "tiendapp/terminos.html", {}),
    ("metodologia", "tiendapp/metodologia.html", {}),
    ("estado_servicio", "tiendapp/servicio.html", {"estado_marcador": "__ESTADO_SERVICIO__"}),
]:
    ruta = reverse(nombre)
    paginas[ruta] = pagina(template, ruta, contexto)
paginas[reverse("estado_json")] = ""

from tiendapp.views import robots, sitemap
for nombre, vista in [("robots", robots), ("sitemap", sitemap)]:
    ruta = reverse(nombre)
    paginas[ruta] = vista(solicitud(ruta)).content.decode("utf-8")

assets = {
    "/static/css/indicadores.css": (ROOT / "static/css/indicadores.css").read_text(encoding="utf-8-sig"),
    "/static/js/grafico.js": (ROOT / "static/js/grafico.js").read_text(encoding="utf-8-sig"),
}
def js(valor):
    return json.dumps(valor, ensure_ascii=True, separators=(",", ":"))

contenido = (
    "const PAGINAS = " + js(paginas) + ";\n"
    "const ASSETS = " + js(assets) + ";\n"
    "const CODIGOS = " + js(CODIGOS_PUBLICOS) + ";\n"
    + (ROOT / "cloudflare/worker.js").read_text(encoding="utf-8-sig")
)
(salida / "worker.mjs").write_text(contenido, encoding="utf-8")
print("Worker generado en .build/worker.mjs")

