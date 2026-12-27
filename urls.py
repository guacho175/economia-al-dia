from django.contrib import admin
from django.urls import path
from tiendapp import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.inicio, name="inicio"),
    path("categoria/<slug:slug>/", views.categoria, name="categoria"),
    path("indicador/<str:codigo>/", views.detalle, name="detalle"),
    path("privacidad/", views.legal, {"pagina": "privacidad"}, name="privacidad"),
    path("cookies/", views.legal, {"pagina": "cookies"}, name="cookies"),
    path("terminos/", views.legal, {"pagina": "terminos"}, name="terminos"),
    path("metodologia/", views.metodologia, name="metodologia"),
    path("estado/", views.estado_servicio, name="estado_servicio"),
    path("estado.json", views.estado_json, name="estado_json"),
    path("robots.txt", views.robots, name="robots"),
    path("sitemap.xml", views.sitemap, name="sitemap"),
    path("Indicadores", views.inicio, name="Indicadores"),
]
for ruta, slug, nombre in [
    ("IndicadoresMonetarios", "monedas", "IndicadoresMonetarios"),
    ("IndicadoresEconomicos", "economia", "IndicadoresEconomicos"),
    ("IndicadoresTasas", "tasas", "IndicadoresTasas"),
    ("IndicadoresCripto", "mercados", "IndicadoresCripto"),
]:
    urlpatterns.append(path(ruta, views.inicio_antiguo, {"slug": slug}, name=nombre))

for ruta, codigo in {
    "PrecioDOLAR": "dolar", "PrecioDOLARintercambio": "dolar_intercambio",
    "PrecioEURO": "euro", "PrecioIPC": "ipc", "PrecioUTM": "utm",
    "TasaIMACEC": "imacec", "TasaTPM": "tpm", "PrecioBITCOIN": "bitcoin",
    "PrecioCOBRE": "libra_cobre", "TasaDESEMPLEO": "tasa_desempleo",
    "PrecioUF": "uf", "PrecioIVP": "ivp",
}.items():
    urlpatterns.append(path(ruta, views.detalle, {"codigo": codigo}, name=ruta))

