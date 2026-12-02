# servicios.py - Tiempo y búsqueda de calles
import requests
import streamlit as st

from datos import (
    CENTRO_MONTERREY, COORDENADAS, LLUVIA_MAX_MM, PROB_LLUVIA_MAX,
    SENSACION_TERMICA_MAX, distancia_entre_puntos, estacion_accesible,
)

# TIEMPO (OPEN-METEO)
URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"

CODIGOS_TIEMPO = {
    0: ("Despejado", "☀️"), 1: ("Casi despejado", "🌤️"), 2: ("Algo nublado", "⛅"),
    3: ("Nublado", "☁️"), 45: ("Niebla", "🌫️"), 48: ("Niebla", "🌫️"),
    51: ("Llovizna", "🌦️"), 53: ("Llovizna", "🌦️"), 55: ("Llovizna fuerte", "🌧️"),
    56: ("Llovizna helada", "🌧️"), 57: ("Llovizna helada", "🌧️"),
    61: ("Lluvia débil", "🌧️"), 63: ("Lluvia", "🌧️"), 65: ("Lluvia fuerte", "🌧️"),
    66: ("Lluvia helada", "🌧️"), 67: ("Lluvia helada", "🌧️"),
    71: ("Nieve", "🌨️"), 73: ("Nieve", "🌨️"), 75: ("Nieve fuerte", "🌨️"), 77: ("Nieve", "🌨️"),
    80: ("Chubascos", "🌦️"), 81: ("Chubascos", "🌧️"), 82: ("Chubascos fuertes", "⛈️"),
    85: ("Chubascos de nieve", "🌨️"), 86: ("Chubascos de nieve", "🌨️"),
    95: ("Tormenta", "⛈️"), 96: ("Tormenta con granizo", "⛈️"), 99: ("Tormenta con granizo", "⛈️"),
}


@st.cache_data(ttl=1800, show_spinner=False)
def obtener_tiempo(fecha_iso, hora):
    params = {
        "latitude": CENTRO_MONTERREY[0],
        "longitude": CENTRO_MONTERREY[1],
        "hourly": "temperature_2m,apparent_temperature,precipitation,precipitation_probability,weather_code",
        "timezone": "America/Monterrey",
        "start_date": fecha_iso,
        "end_date": fecha_iso,
    }
    try:
        r = requests.get(URL_OPEN_METEO, params=params, timeout=10)
        r.raise_for_status()
        datos = r.json()["hourly"]
    except Exception:
        return None

    i = min(hora, len(datos["time"]) - 1)
    codigo = datos["weather_code"][i]
    texto, emoji = CODIGOS_TIEMPO.get(codigo, ("Desconocido", "🌡️"))
    lluvia = datos["precipitation"][i] or 0
    prob = datos["precipitation_probability"][i]
    sensacion = datos["apparent_temperature"][i]

    motivos = []
    if lluvia >= LLUVIA_MAX_MM or codigo >= 51:
        motivos.append("llueve")
    if prob is not None and prob >= PROB_LLUVIA_MAX:
        motivos.append(f"hay un {prob} % de probabilidad de lluvia")
    if sensacion is not None and sensacion >= SENSACION_TERMICA_MAX:
        motivos.append(f"hace mucho calor ({sensacion:.0f} °C de sensación)")

    return {
        "temperatura": datos["temperature_2m"][i],
        "sensacion": sensacion,
        "lluvia_mm": lluvia,
        "prob_lluvia": prob,
        "texto": texto,
        "emoji": emoji,
        "buen_tiempo": not motivos,
        "motivos": motivos,
    }


# BUSCAR CALLES (OPENSTREETMAP)
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
CABECERAS = {"User-Agent": "MetrorreyAEstrella/1.0"}
CAJA_MONTERREY = "-100.95,26.25,-99.75,25.25"


@st.cache_data(ttl=86400, show_spinner=False)
def buscar_direccion(texto):
    params = {
        "q": texto,
        "format": "jsonv2",
        "limit": 5,
        "countrycodes": "mx",
        "viewbox": CAJA_MONTERREY,
        "bounded": 0,
        "accept-language": "es",
    }
    try:
        r = requests.get(URL_NOMINATIM, params=params, headers=CABECERAS, timeout=10)
        r.raise_for_status()
        return [(x["display_name"], float(x["lat"]), float(x["lon"])) for x in r.json()]
    except Exception:
        return None


def estacion_mas_cercana(lat, lon, solo_accesibles=False):
    candidatas = [e for e in COORDENADAS if not solo_accesibles or estacion_accesible(e)]
    mejor = min(candidatas, key=lambda e: distancia_entre_puntos((lat, lon), COORDENADAS[e]))
    metros = distancia_entre_puntos((lat, lon), COORDENADAS[mejor]) * 1000
    return mejor, metros
