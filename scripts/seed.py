"""Carga inicial de datos públicos para el Worker."""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")
import django
django.setup()
from tiendapp.indicadores import CODIGOS_PUBLICOS, consultar

resumen, _ = consultar()
if not resumen:
    raise SystemExit("Fuente no disponible")
from concurrent.futures import ThreadPoolExecutor
import time

def cargar(codigo):
    for intento in range(3):
        datos, _ = consultar(codigo)
        if datos and datos.get("serie"):
            return codigo, datos["serie"]
        time.sleep(1 + intento)
    print("Serie pendiente:", codigo)
    return codigo, [resumen[codigo]] if codigo in resumen else []

with ThreadPoolExecutor(max_workers=3) as pool:
    series = dict(pool.map(cargar, CODIGOS_PUBLICOS))
salida = root / ".build"
salida.mkdir(exist_ok=True)
(salida / "seed.json").write_text(json.dumps({
    "dia": datetime.now(timezone.utc).date().isoformat(), "resumen": resumen, "series": series,
}, ensure_ascii=False), encoding="utf-8")
print("Instantánea guardada en .build/seed.json")

