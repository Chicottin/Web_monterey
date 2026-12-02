# datos.py - Datos del metro de Monterrey
import math


# AYUDA PARA ESCRIBIR HORAS

def hm(texto):
    h, m = texto.split(":")
    return int(h) * 60 + int(m)


def cada(desde, hasta, minutos):
    return list(range(hm(desde), hm(hasta), minutos))


# HORARIOS
SALIDAS_L1_L2 = sorted(
    [hm("5:00"), hm("5:10")]
    + cada("5:20", "10:00", 10)
    + [hm("10:00"), hm("10:15")]
    + cada("10:30", "14:30", 15)
    + [hm("14:30"), hm("14:40")]
    + cada("14:50", "22:30", 10)
    + [hm(h) for h in ("22:30", "22:45", "23:00", "23:15", "23:30", "23:45", "23:55")]
)

SALIDAS_L3 = sorted(
    [hm("5:00"), hm("5:15")]
    + cada("5:30", "11:30", 15)
    + [hm("11:30"), hm("11:45")]
    + cada("12:00", "17:30", 15)
    + [hm("17:30"), hm("17:45")]
    + cada("18:00", "23:00", 15)
    + [hm(h) for h in ("23:00", "23:15", "23:30", "23:45", "23:55")]
)

# LÍNEAS
LINEAS = {
    "L1": {
        "nombre": "Línea 1",
        "color": "#F5A623",
        "estaciones": [
            "Talleres", "San Bernabé", "Unidad Modelo", "Aztlán", "Penitenciaría",
            "Alfonso Reyes", "Mitras", "Simón Bolívar", "Hospital", "Edison",
            "Central", "Cuauhtémoc", "Del Golfo", "Félix U. Gómez",
            "Parque Fundidora", "Y Griega", "Eloy Cavazos", "Lerdo de Tejada",
            "Exposición",
        ],
        "minutos_tramo": [2] * 18,
        "salidas": SALIDAS_L1_L2,
    },
    "L2": {
        "nombre": "Línea 2",
        "color": "#4CAF50",
        "estaciones": [
            "Sendero", "Santiago Tapia", "San Nicolás", "Anáhuac", "Universidad",
            "Niños Héroes", "Regina", "General Anaya", "Cuauhtémoc", "Alameda",
            "Fundadores", "Padre Mier", "General I. Zaragoza",
        ],
        "minutos_tramo": [1, 2, 2, 3, 2, 2, 1, 2, 2, 1, 1, 2],
        "salidas": SALIDAS_L1_L2,
    },
    "L3": {
        "nombre": "Línea 3",
        "color": "#E8541E",
        "estaciones": [
            "General I. Zaragoza", "Santa Lucía", "Colonia Obrera", "Félix U. Gómez",
            "Metalúrgicos", "Colonia Moderna", "Ruiz Cortines", "Los Ángeles",
            "Hospital Metropolitano",
        ],
        "minutos_tramo": [2, 1, 2, 2, 2, 1, 2, 2],
        "salidas": SALIDAS_L3,
    },
}

# COORDENADAS
COORDENADAS = {
    # Línea 1
    "Talleres": (25.75389, -100.36528),
    "San Bernabé": (25.74833, -100.36167),
    "Unidad Modelo": (25.74194, -100.35500),
    "Aztlán": (25.73222, -100.34750),
    "Penitenciaría": (25.72333, -100.34250),
    "Alfonso Reyes": (25.71611, -100.34250),
    "Mitras": (25.70556, -100.34250),
    "Simón Bolívar": (25.69904, -100.34324),
    "Hospital": (25.69194, -100.34417),
    "Edison": (25.68694, -100.33361),
    "Central": (25.68694,  -100.32444),
    "Cuauhtémoc": (25.68611, -100.31694),
    "Del Golfo": (25.68512, -100.30663),
    "Félix U. Gómez": (25.68389, -100.29667),
    "Parque Fundidora": (25.68361, -100.28806),
    "Y Griega": (25.68332, -100.27933),
    "Eloy Cavazos": (25.68000, -100.26417),
    "Lerdo de Tejada": (25.67972, -100.25278),
    "Exposición": (25.67944, -100.24556),
    # Línea 2
    "Sendero": (25.76861, -100.29278),
    "Santiago Tapia": (25.75926, -100.29568),
    "San Nicolás": (25.75262, -100.29805),
    "Anáhuac": (25.74028, -100.30250),
    "Universidad": (25.72444, -100.30833),
    "Niños Héroes": (25.71722, -100.31111),
    "Regina": (25.70790, -100.31410),
    "General Anaya": (25.69694, -100.31667),
    "Alameda": (25.67694, -100.31833),
    "Fundadores": (25.67267, -100.31970),
    "Padre Mier": (25.66888, -100.31544),
    "General I. Zaragoza": (25.66778, -100.31028),
    # Línea 3
    "Santa Lucía": (25.67140, -100.29855),
    "Colonia Obrera": (25.67835, -100.29760),
    "Metalúrgicos": (25.68996, -100.29598),
    "Colonia Moderna": (25.70046, -100.29260),
    "Ruiz Cortines": (25.70375, -100.28796),
    "Los Ángeles": (25.70812, -100.28171),
    "Hospital Metropolitano": (25.71376, -100.27359),
}

# TRANSBORDOS Y CONTINUACIÓN L2-L3
TIEMPO_TRANSBORDO_MIN = {
    "Cuauhtémoc": 4,
    "Félix U. Gómez": 2,
}

SIGUE_SIN_ESPERAR = False

CONTINUACIONES = {
    ("General I. Zaragoza", "L2", 1): ("L3", 1),
    ("General I. Zaragoza", "L3", -1): ("L2", -1),
}

# ACCESIBILIDAD (ANDENES CON ASCENSOR)
ANDENES_CON_ASCENSOR = {
    ("Santa Lucía", "L3"), ("Colonia Obrera", "L3"), ("Félix U. Gómez", "L3"),
    ("Metalúrgicos", "L3"), ("Colonia Moderna", "L3"), ("Ruiz Cortines", "L3"),
    ("Los Ángeles", "L3"), ("Hospital Metropolitano", "L3"),
    ("San Nicolás", "L2"), ("Universidad", "L2"), ("Niños Héroes", "L2"), ("Regina", "L2"),
}

# ANDAR
VELOCIDAD_ANDANDO_KMH = 5.0
FACTOR_RODEO = 1.3
TIEMPO_SALIR_ENTRAR_MIN = 2

# BUEN TIEMPO Y FUENTES
LLUVIA_MAX_MM = 0.5
PROB_LLUVIA_MAX = 40
SENSACION_TERMICA_MAX = 32

CENTRO_MONTERREY = (25.6866, -100.3161)

FUENTES = [
    "Estaciones y transbordos: el plano del metro del enunciado.",
    "Horarios y minutos entre estaciones: los horarios oficiales en PDF de las tres líneas.",
    "Que el tren de la Línea 2 sigue como Línea 3 en Zaragoza: Wikipedia.",
    "Coordenadas de las estaciones: Wikipedia, Wikidata y OpenStreetMap.",
    "Ascensores de la Línea 3: un contrato de mantenimiento de Metrorrey de 2026.",
    "Ascensores de la Línea 2: un documento de Metrorrey de 2023 y Wikipedia.",
    "El tiempo: Open-Meteo.",
    "Buscar calles: OpenStreetMap.",
]


# FUNCIONES DE AYUDA
def distancia_km(est_a, est_b):
    return distancia_entre_puntos(COORDENADAS[est_a], COORDENADAS[est_b])


def distancia_entre_puntos(p1, p2):
    lat1, lon1 = map(math.radians, p1)
    lat2, lon2 = map(math.radians, p2)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def tiempo_andando_min(est_a, est_b):
    km = distancia_km(est_a, est_b) * FACTOR_RODEO
    return km / VELOCIDAD_ANDANDO_KMH * 60 + TIEMPO_SALIR_ENTRAR_MIN


def texto_hora(minutos):
    minutos = round(minutos) % (24 * 60)
    return f"{minutos // 60}:{minutos % 60:02d}"


def tiene_ascensor(estacion, linea):
    return (estacion, linea) in ANDENES_CON_ASCENSOR


def estacion_accesible(estacion):
    return any(tiene_ascensor(estacion, l) for l in LINEAS_DE_ESTACION[estacion])


TODAS_LAS_ESTACIONES = sorted(COORDENADAS.keys())
LINEAS_DE_ESTACION = {
    est: [l for l, info in LINEAS.items() if est in info["estaciones"]]
    for est in TODAS_LAS_ESTACIONES
}
PRIMER_TREN = min(min(info["salidas"]) for info in LINEAS.values())
ULTIMO_TREN = max(max(info["salidas"]) for info in LINEAS.values())
