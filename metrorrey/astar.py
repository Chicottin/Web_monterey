# astar.py - Algoritmo A*
import bisect
import heapq
import itertools
from dataclasses import dataclass, field

from datos import (
    CONTINUACIONES, SIGUE_SIN_ESPERAR, LINEAS, LINEAS_DE_ESTACION, TODAS_LAS_ESTACIONES, TIEMPO_TRANSBORDO_MIN,
    VELOCIDAD_ANDANDO_KMH, FACTOR_RODEO, distancia_km, tiempo_andando_min,
    tiene_ascensor, texto_hora,
)

PENALIZACION_TRANSBORDO = 1000


@dataclass
class Movimiento:
    tipo: str
    desde: str
    hasta: str
    linea: str | None
    sentido: int | None
    minutos: float
    espera: float = 0.0
    hora_fin: float = 0


@dataclass
class Ruta:
    movimientos: list
    minutos_totales: float
    transbordos: int
    metros_andando: float
    nodos_explorados: int
    hora_salida: float = 0
    hora_llegada: float = 0
    desglose: dict = field(default_factory=dict)


# PREPARAR DATOS
def _minutos_desde_cabecera(linea, sentido):
    est = LINEAS[linea]["estaciones"]
    tramos = LINEAS[linea]["minutos_tramo"]
    if sentido == -1:
        est, tramos = est[::-1], tramos[::-1]
    acumulado, resultado = 0, {}
    for i, e in enumerate(est):
        resultado[e] = acumulado
        if i < len(tramos):
            acumulado += tramos[i]
    return resultado


DESFASE = {(l, s): _minutos_desde_cabecera(l, s) for l in LINEAS for s in (1, -1)}

MINUTOS_TRAMO = {}
for _l, _info in LINEAS.items():
    _est = _info["estaciones"]
    for _i, _m in enumerate(_info["minutos_tramo"]):
        MINUTOS_TRAMO[(_est[_i], _est[_i + 1], _l)] = _m
        MINUTOS_TRAMO[(_est[_i + 1], _est[_i], _l)] = _m

VELOCIDAD_MAXIMA_KMH = max(
    [distancia_km(a, b) / (m / 60) for (a, b, _), m in MINUTOS_TRAMO.items()] + [VELOCIDAD_ANDANDO_KMH]
)


def proxima_salida(linea, sentido, estacion, hora):
    desfase = DESFASE[(linea, sentido)][estacion]
    salidas = LINEAS[linea]["salidas"]
    i = bisect.bisect_left(salidas, hora - desfase)
    if i == len(salidas):
        return None
    return salidas[i] + desfase


def heuristica(estacion, destino):
    return distancia_km(estacion, destino) / VELOCIDAD_MAXIMA_KMH * 60


def siguiente_en_linea(estacion, linea, sentido):
    est = LINEAS[linea]["estaciones"]
    j = est.index(estacion) + sentido
    return est[j] if 0 <= j < len(est) else None


def direccion(linea, sentido):
    est = LINEAS[linea]["estaciones"]
    return est[-1] if sentido == 1 else est[0]


# SUCESORES Y COSTE
def sucesores(estado, hora, origen, destino, permitir_andar, accesible):
    estacion, linea, sentido = estado
    resultado = []

    def puede_usar(est, lin):
        return (not accesible) or tiene_ascensor(est, lin)

    if linea is None:
        for l in LINEAS_DE_ESTACION[estacion]:
            if not puede_usar(estacion, l):
                continue
            for s in (1, -1):
                if siguiente_en_linea(estacion, l, s) is None:
                    continue
                salida = proxima_salida(l, s, estacion, hora)
                if salida is None:
                    continue
                espera = salida - hora
                resultado.append(((estacion, l, s),
                                  Movimiento("subir", estacion, estacion, l, s, espera, espera, salida)))
    else:
        siguiente = siguiente_en_linea(estacion, linea, sentido)
        if siguiente is not None:
            minutos = MINUTOS_TRAMO[(estacion, siguiente, linea)]
            resultado.append(((siguiente, linea, sentido),
                              Movimiento("viajar", estacion, siguiente, linea, sentido, minutos, 0, hora + minutos)))
        if (estacion, linea, sentido) in CONTINUACIONES:
            otra, s2 = CONTINUACIONES[(estacion, linea, sentido)]
            salida = hora if SIGUE_SIN_ESPERAR else proxima_salida(otra, s2, estacion, hora)
            if salida is not None:
                resultado.append(((estacion, otra, s2),
                                  Movimiento("continuar", estacion, estacion, otra, s2,
                                             salida - hora, salida - hora, salida)))
        for otra in LINEAS_DE_ESTACION[estacion]:
            if estacion not in TIEMPO_TRANSBORDO_MIN:
                break
            if otra == linea or not (puede_usar(estacion, linea) and puede_usar(estacion, otra)):
                continue
            listo = hora + TIEMPO_TRANSBORDO_MIN[estacion]
            for s in (1, -1):
                if siguiente_en_linea(estacion, otra, s) is None:
                    continue
                salida = proxima_salida(otra, s, estacion, listo)
                if salida is None:
                    continue
                resultado.append(((estacion, otra, s),
                                  Movimiento("cambiar", estacion, estacion, otra, s,
                                             salida - hora, salida - listo, salida)))

    en_origen = linea is None and estacion == origen
    puede_andar = (linea is not None and puede_usar(estacion, linea)) or en_origen
    if permitir_andar and puede_andar:
        for otra in TODAS_LAS_ESTACIONES:
            if otra == estacion or (en_origen and otra == destino):
                continue
            minutos = tiempo_andando_min(estacion, otra)
            resultado.append(((otra, None, None),
                              Movimiento("andar", estacion, otra, None, None, minutos, 0, hora + minutos)))

    return resultado


def coste(mov, modo):
    c = mov.minutos
    if modo == "transbordos" and mov.tipo in ("subir", "cambiar"):
        c += PENALIZACION_TRANSBORDO
    if mov.tipo in ("subir", "cambiar", "andar"):
        c += 0.01
    return c


def es_objetivo(estado, destino, accesible):
    estacion, linea, _ = estado
    if estacion != destino:
        return False
    return (not accesible) or linea is None or tiene_ascensor(estacion, linea)


# A*
def a_estrella(origen, destino, hora_salida, modo="rapida", permitir_andar=False, accesible=False):
    if modo == "transbordos":
        permitir_andar = False
    if origen == destino:
        return Ruta([], 0, 0, 0, 0, hora_salida, hora_salida, {"tren": 0, "espera": 0, "cambio": 0, "andar": 0})

    inicio = (origen, None, None)
    contador = itertools.count()
    abiertos = [(heuristica(origen, destino), next(contador), 0.0, hora_salida, inicio)]
    mejor_g = {inicio: 0.0}
    padre = {inicio: None}
    cerrados = set()

    while abiertos:
        _, _, g, hora, estado = heapq.heappop(abiertos)
        if estado in cerrados:
            continue
        if es_objetivo(estado, destino, accesible):
            return _construir_ruta(estado, padre, len(cerrados) + 1, hora_salida)
        cerrados.add(estado)

        for siguiente, mov in sucesores(estado, hora, origen, destino, permitir_andar, accesible):
            if siguiente in cerrados:
                continue
            nuevo_g = g + coste(mov, modo)
            if nuevo_g < mejor_g.get(siguiente, float("inf")):
                mejor_g[siguiente] = nuevo_g
                padre[siguiente] = (estado, mov)
                f = nuevo_g + heuristica(siguiente[0], destino)
                heapq.heappush(abiertos, (f, next(contador), nuevo_g, mov.hora_fin, siguiente))

    return None


def _construir_ruta(estado_final, padre, nodos_explorados, hora_salida):
    movimientos = []
    estado = estado_final
    while padre[estado] is not None:
        anterior, mov = padre[estado]
        movimientos.append(mov)
        estado = anterior
    movimientos.reverse()

    desglose = {"tren": 0.0, "espera": 0.0, "cambio": 0.0, "andar": 0.0}
    metros = 0.0
    subidas = 0
    for m in movimientos:
        if m.tipo == "viajar":
            desglose["tren"] += m.minutos
        elif m.tipo in ("subir", "cambiar"):
            subidas += 1
            desglose["espera"] += m.espera
            desglose["cambio"] += m.minutos - m.espera
        elif m.tipo == "continuar":
            desglose["espera"] += m.espera
        elif m.tipo == "andar":
            desglose["andar"] += m.minutos
            metros += distancia_km(m.desde, m.hasta) * FACTOR_RODEO * 1000

    hora_llegada = movimientos[-1].hora_fin if movimientos else hora_salida
    return Ruta(
        movimientos=movimientos,
        minutos_totales=hora_llegada - hora_salida,
        transbordos=max(subidas - 1, 0),
        metros_andando=metros,
        nodos_explorados=nodos_explorados,
        hora_salida=hora_salida,
        hora_llegada=hora_llegada,
        desglose=desglose,
    )


# PASOS PARA EL USUARIO
def generar_pasos(ruta):
    pasos = []
    movs = ruta.movimientos
    i = 0
    while i < len(movs):
        m = movs[i]
        if m.tipo in ("subir", "cambiar", "continuar"):
            linea = m.linea
            estaciones = [m.desde]
            minutos_tren = 0.0
            llegada = m.hora_fin
            j = i + 1
            while j < len(movs) and movs[j].tipo == "viajar":
                estaciones.append(movs[j].hasta)
                minutos_tren += movs[j].minutos
                llegada = movs[j].hora_fin
                j += 1
            sigue = j < len(movs) and movs[j].tipo == "continuar"
            if len(estaciones) > 1:
                nombre = LINEAS[linea]["nombre"]
                hacia = direccion(linea, m.sentido)
                paradas = len(estaciones) - 1
                final = (f"y <b>no te bajes en {estaciones[-1]}</b>: el tren sigue como "
                         f"<b>{LINEAS[movs[j].linea]['nombre']}</b>." if sigue
                         else f"y bájate en <b>{estaciones[-1]}</b>.")
                if m.tipo == "continuar":
                    texto = (f"Sigue en el mismo tren, que ahora es la <b>{nombre}</b> dirección <b>{hacia}</b>, "
                             + final)
                else:
                    verbo = "coge" if m.tipo == "subir" else "cambia a"
                    texto = (f"En <b>{m.desde}</b> {verbo} la <b>{nombre}</b> dirección <b>{hacia}</b> "
                             f"(tren de las <b>{texto_hora(m.hora_fin)}</b>) {final}")
                detalle = (f"{paradas} parada{'s' if paradas != 1 else ''} · "
                           f"{minutos_tren:.0f} min en el tren · "
                           + (f"llegas a {estaciones[-1]} a las {texto_hora(llegada)}" if sigue
                              else f"llegas a las {texto_hora(llegada)}"))
                if m.espera >= 0.5:
                    detalle += (f" · el tren espera parado {m.espera:.0f} min en {m.desde}" if m.tipo == "continuar"
                                else f" · esperas {m.espera:.0f} min")
                if m.tipo == "cambiar":
                    detalle += f" · {TIEMPO_TRANSBORDO_MIN[m.desde]} min para cambiar de andén"
                pasos.append({"tipo": "metro", "linea": linea, "texto": texto,
                              "detalle": detalle, "estaciones": estaciones})
            i = j
        elif m.tipo == "andar":
            metros = distancia_km(m.desde, m.hasta) * FACTOR_RODEO * 1000
            texto = (f"Sal de la estación <b>{m.desde}</b> y camina hasta la estación "
                     f"<b>{m.hasta}</b>.")
            detalle = (f"unos {m.minutos:.0f} min · ≈ {metros:,.0f} m".replace(",", ".")
                       + f" · llegas a las {texto_hora(m.hora_fin)}")
            pasos.append({"tipo": "andar", "linea": None, "texto": texto,
                          "detalle": detalle, "estaciones": [m.desde, m.hasta]})
            i += 1
        else:
            i += 1

    if movs:
        destino = movs[-1].hasta
        pasos.append({"tipo": "llegada", "linea": None,
                      "texto": f"Has llegado a <b>{destino}</b>.", "detalle": "",
                      "estaciones": [destino]})
    return pasos


def misma_ruta(r1, r2):
    if r1 is None or r2 is None:
        return False
    return [(m.tipo, m.desde, m.hasta, m.linea, m.hora_fin) for m in r1.movimientos] == \
           [(m.tipo, m.desde, m.hasta, m.linea, m.hora_fin) for m in r2.movimientos]
