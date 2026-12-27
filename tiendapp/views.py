from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from xml.etree.ElementTree import Element, SubElement, tostring

from .indicadores import CODIGOS_PUBLICOS, INDICADORES, consultar, ficha, numero, fecha_publicacion

CATEGORIAS = ("Monedas", "Economía", "Tasas", "Mercados")
SLUGS = {"monedas": "Monedas", "economia": "Economía", "tasas": "Tasas", "mercados": "Mercados"}


def inicio(request):
    datos, estado = consultar()
    fichas = [ficha(codigo, (datos or {}).get(codigo)) for codigo in CODIGOS_PUBLICOS]
    return render(request, "tiendapp/dashboard.html", {
        "fichas": fichas, "categorias": CATEGORIAS, "estado": estado,
    })


def categoria(request, slug):
    nombre = SLUGS.get(slug)
    if not nombre:
        raise Http404
    datos, estado = consultar()
    fichas = [ficha(codigo, (datos or {}).get(codigo)) for codigo in CODIGOS_PUBLICOS
              if INDICADORES[codigo][2] == nombre]
    return render(request, "tiendapp/dashboard.html", {
        "fichas": fichas, "categorias": CATEGORIAS, "seleccion": nombre, "estado": estado,
    })


def detalle(request, codigo):
    if codigo not in INDICADORES:
        raise Http404
    datos, estado = consultar(codigo)
    serie = [p for p in (datos or {}).get("serie", [])
             if isinstance(p, dict) and isinstance(p.get("valor"), (int, float))]
    serie.sort(key=lambda p: p.get("fecha", ""))
    actual = ficha(codigo, serie[-1] if serie else {})
    grafico = []
    if len(serie) > 1:
        valores = [p["valor"] for p in serie]
        minimo, maximo = min(valores), max(valores)
        rango = maximo - minimo or 1
        grafico = [{
            "x": round(20 + i * 760 / (len(serie) - 1), 2),
            "y": round(180 - (p["valor"] - minimo) * 150 / rango, 2),
            "fecha": fecha_publicacion(p.get("fecha")), "valor": numero(p["valor"]),
        } for i, p in enumerate(serie)]
    puntos = " ".join(f'{p["x"]},{p["y"]}' for p in grafico)
    filas = [{"fecha": fecha_publicacion(p.get("fecha")), "valor": numero(p["valor"])}
             for p in reversed(serie)]
    return render(request, "tiendapp/detalle.html", {
        "actual": actual, "filas": filas, "puntos": puntos, "grafico": grafico, "estado": estado,
    })


def robots(request):
    sitemap = request.build_absolute_uri(reverse("sitemap"))
    return HttpResponse("User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: " + sitemap + "\n", content_type="text/plain; charset=utf-8")


def sitemap(request):
    rutas = [reverse("inicio"), reverse("metodologia"), reverse("estado_servicio"), reverse("privacidad"), reverse("cookies"), reverse("terminos")]
    rutas += [reverse("categoria", args=[slug]) for slug in SLUGS]
    rutas += [reverse("detalle", args=[codigo]) for codigo in CODIGOS_PUBLICOS]
    raiz = Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for ruta in rutas:
        SubElement(SubElement(raiz, "url"), "loc").text = request.build_absolute_uri(ruta)
    return HttpResponse(tostring(raiz, encoding="utf-8", xml_declaration=True), content_type="application/xml")


def inicio_antiguo(request, slug):
    return HttpResponseRedirect(reverse("categoria", args=[slug]))



def metodologia(request):
    return render(request, "tiendapp/metodologia.html")


def estado_servicio(request):
    return render(request, "tiendapp/servicio.html", {"estado_local": True})


def estado_json(request):
    from django.http import JsonResponse
    return JsonResponse({"entorno": "desarrollo", "mensaje": "La programacion se ejecuta en Cloudflare."})


def legal(request, pagina):
    if pagina not in ("privacidad", "cookies", "terminos"):
        raise Http404
    return render(request, "tiendapp/" + pagina + ".html")
