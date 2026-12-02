# pruebas.py - Rutas de ejemplo por terminal
import re

from astar import a_estrella, generar_pasos
from datos import hm, texto_hora

EJEMPLOS = [
    ("Sendero", "Exposición", "8:03", False, False),
    ("Regina", "Los Ángeles", "10:20", False, False),
    ("Central", "Anáhuac", "12:07", True, False),
    ("Universidad", "Ruiz Cortines", "13:05", True, True),
    ("Talleres", "Hospital Metropolitano", "23:40", False, False),
]

for origen, destino, hora, andar, accesible in EJEMPLOS:
    for modo, titulo in (("rapida", "MÁS RÁPIDA"), ("transbordos", "MENOS TRANSBORDOS")):
        r = a_estrella(origen, destino, hm(hora), modo, andar, accesible)
        extra = (" · andar" if andar else "") + (" · accesible" if accesible else "")
        if r is None:
            print(f"\n{origen} -> {destino} a las {hora}  [{titulo}{extra}]  sin ruta")
            continue
        print(f"\n{origen} -> {destino} a las {hora}  [{titulo}{extra}]  llega a las "
              f"{texto_hora(r.hora_llegada)} ({r.minutos_totales:.0f} min) · "
              f"{r.transbordos} transbordos · {r.nodos_explorados} nodos explorados")
        for p in generar_pasos(r):
            texto = re.sub(r"<[^>]+>", "", p["texto"])
            print(f"   - {texto}  {('(' + p['detalle'] + ')') if p['detalle'] else ''}")
