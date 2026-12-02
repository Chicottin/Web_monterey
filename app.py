# app.py - Página web (Streamlit)
import html
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import folium
import streamlit as st
from streamlit_folium import st_folium

from astar import a_estrella, generar_pasos, misma_ruta
from datos import (
    CENTRO_MONTERREY, COORDENADAS, FACTOR_RODEO, FUENTES, LINEAS, LINEAS_DE_ESTACION,
    PRIMER_TREN, TODAS_LAS_ESTACIONES, VELOCIDAD_ANDANDO_KMH, distancia_entre_puntos,
    estacion_accesible, texto_hora, tiene_ascensor,
)
from servicios import buscar_direccion, estacion_mas_cercana, obtener_tiempo

ZONA_MONTERREY = ZoneInfo("America/Monterrey")

st.set_page_config(page_title="Metrorrey · Rutas con A*", page_icon="🚇", layout="wide")

# ESTILO
st.markdown("""
<style>
.cabecera {background: linear-gradient(120deg, #0B2A5B 0%, #123D80 100%); color: white;
           padding: 22px 28px; border-radius: 16px; margin-bottom: 18px;
           border-bottom: 6px solid #E30613;}
.cabecera h1 {color: white; margin: 0; font-size: 2rem;}
.cabecera p {color: #DCE6F5; margin: 4px 0 0 0;}
.tarjeta {background: white; border: 1px solid #E6E9EF; border-radius: 14px; padding: 14px 18px;
          box-shadow: 0 2px 8px rgba(16, 24, 40, .06); height: 100%;}
.tarjeta .etiqueta {color: #667085; font-size: .85rem;}
.tarjeta .valor {font-size: 1.8rem; font-weight: 700; color: #0B2A5B; line-height: 1.2;}
.tarjeta .extra {color: #667085; font-size: .8rem;}
.tiempo {border-radius: 14px; padding: 14px 18px; margin-bottom: 14px;}
.tiempo.bueno {background: #ECFDF3; border: 1px solid #ABEFC6;}
.tiempo.malo {background: #FEF3F2; border: 1px solid #FECDCA;}
.tiempo.nada {background: #F2F4F7; border: 1px solid #D0D5DD;}
.paso {display: flex; gap: 14px; align-items: flex-start; padding: 12px 0;
       border-bottom: 1px dashed #E4E7EC;}
.paso:last-child {border-bottom: none;}
.paso .icono {min-width: 40px; height: 40px; border-radius: 50%; display: flex;
              align-items: center; justify-content: center; font-size: 1.2rem; color: white;}
.paso .texto {font-size: 1rem; color: #101828;}
.paso .detalle {font-size: .82rem; color: #667085; margin-top: 2px;}
.pastilla {display: inline-block; padding: 1px 10px; border-radius: 999px; color: white;
           font-weight: 700; font-size: .85rem;}
.desglose {color: #475467; font-size: .85rem; margin-top: 8px;}
</style>
""", unsafe_allow_html=True)


def pastilla(linea):
    info = LINEAS[linea]
    return f'<span class="pastilla" style="background:{info["color"]}">{info["nombre"]}</span>'


def tarjeta(etiqueta, valor, extra=""):
    return (f'<div class="tarjeta"><div class="etiqueta">{etiqueta}</div>'
            f'<div class="valor">{valor}</div><div class="extra">{extra}</div></div>')


def metros_texto(metros):
    return f"{metros:,.0f} m".replace(",", ".")


def minutos_andando(metros):
    return metros * FACTOR_RODEO / (VELOCIDAD_ANDANDO_KMH * 1000 / 60)


def nombre_estacion(e):
    return f"{e}  ·  {' / '.join(LINEAS_DE_ESTACION[e])}" + ("  ♿" if estacion_accesible(e) else "")


# ESTADO DE LA PÁGINA
st.session_state.setdefault("est_origen", "Sendero")
st.session_state.setdefault("est_destino", "Exposición")
st.session_state.setdefault("clic_para", "Origen")

pendiente = st.session_state.pop("seleccion_mapa", None)
if pendiente:
    clave, est = pendiente
    st.session_state[f"modo_{clave}"] = "Estación"
    st.session_state[f"est_{clave}"] = est
    st.session_state["clic_para"] = "Destino" if clave == "origen" else "Origen"


def reiniciar():
    for k in ("consulta", "est_origen", "est_destino", "modo_origen", "modo_destino",
              "txt_origen", "txt_destino", "res_origen", "res_destino", "clic_para",
              "seleccion_mapa", "accesible", "fecha", "hora", "andar"):
        st.session_state.pop(k, None)
    st.session_state["est_origen"] = "Sendero"
    st.session_state["est_destino"] = "Exposición"
    st.session_state["clic_para"] = "Origen"


# BARRA LATERAL
def elegir_punto(titulo, clave):
    st.sidebar.markdown(f"#### {titulo}")
    modo = st.sidebar.radio(titulo, ["Estación", "Calle o lugar"], key=f"modo_{clave}",
                            horizontal=True, label_visibility="collapsed")
    if modo == "Estación":
        estacion = st.sidebar.selectbox("Estación", TODAS_LAS_ESTACIONES, key=f"est_{clave}",
                                        format_func=nombre_estacion, label_visibility="collapsed")
        return {"estacion": estacion, "direccion": None, "metros": 0}

    texto = st.sidebar.text_input("Calle", key=f"txt_{clave}", label_visibility="collapsed",
                                  placeholder="Ej.: Av. Constitución 400, Centro")
    if not texto.strip():
        return None
    resultados = buscar_direccion(texto.strip())
    if resultados is None:
        st.sidebar.error("No se ha podido buscar la calle (¿hay internet?).")
        return None
    if not resultados:
        st.sidebar.warning("No encuentro esa calle en Monterrey. Prueba a escribirla de otra forma.")
        return None
    nombre, lat, lon = st.sidebar.selectbox(
        "¿Cuál de estas?", resultados, key=f"res_{clave}",
        format_func=lambda r: r[0][:80] + ("…" if len(r[0]) > 80 else ""))
    accesible = st.session_state.get("accesible", False)
    estacion, metros = estacion_mas_cercana(lat, lon, solo_accesibles=accesible)
    st.sidebar.success(f"Estación {'accesible ' if accesible else ''}más cercana: **{estacion}** "
                       f"(a {metros_texto(metros)}, unos {minutos_andando(metros):.0f} min andando)")
    return {"estacion": estacion, "direccion": (nombre, lat, lon), "metros": metros}


st.sidebar.markdown("## 🚇 Planifica tu viaje")
st.sidebar.caption("También puedes elegir las estaciones haciendo clic en el mapa.")
accesible = st.sidebar.toggle("♿ Ruta accesible (solo estaciones con ascensor)", key="accesible",
                              help="Solo te subes, te bajas o cambias de línea en andenes con ascensor confirmado.")
origen = elegir_punto("📍 ¿Desde dónde sales?", "origen")
destino = elegir_punto("🏁 ¿Adónde vas?", "destino")

st.sidebar.markdown("#### 🕒 ¿Cuándo sales?")
ahora = datetime.now(ZONA_MONTERREY)
redondeada = (ahora + timedelta(minutes=5 - ahora.minute % 5)).replace(second=0, microsecond=0)
col_f, col_h = st.sidebar.columns(2)
fecha = col_f.date_input("Día", value=redondeada.date(), format="DD/MM/YYYY", key="fecha")
hora = col_h.time_input("Hora", value=redondeada.time(), step=300, key="hora")
st.sidebar.caption(f"Hora de Monterrey (allí ahora son las {ahora:%H:%M}). "
                   "Se usan los horarios reales de cada línea.")

permitir_andar = st.sidebar.toggle("Proponer tramos andando si hace buen tiempo", value=True, key="andar")

if st.sidebar.button("🔍 Buscar ruta", type="primary", use_container_width=True):
    if origen is None or destino is None:
        st.sidebar.error("Elige primero de dónde sales y adónde vas.")
    else:
        st.session_state["consulta"] = {
            "origen": origen, "destino": destino, "fecha": fecha, "hora": hora,
            "permitir_andar": permitir_andar, "accesible": accesible,
        }

if "consulta" in st.session_state:
    st.sidebar.button("🔄 Nueva búsqueda", on_click=reiniciar, use_container_width=True,
                      key="nueva_lateral", help="Borra el resultado y vuelve a empezar")


# MAPA
def dibujar_mapa(pasos=None, consulta=None, marcar=None, ver_accesibles=False):
    mapa = folium.Map(location=CENTRO_MONTERREY, zoom_start=12, tiles="OpenStreetMap",
                      control_scale=True)
    hay_ruta = bool(pasos)

    for info in LINEAS.values():
        folium.PolyLine([COORDENADAS[e] for e in info["estaciones"]], color=info["color"],
                        weight=3 if hay_ruta else 6, opacity=0.3 if hay_ruta else 0.9,
                        tooltip=info["nombre"]).add_to(mapa)
    for est, punto in COORDENADAS.items():
        transbordo = len(LINEAS_DE_ESTACION[est]) > 1
        apta = estacion_accesible(est)
        resaltar = ver_accesibles and apta
        folium.CircleMarker(punto, radius=7 if (transbordo or resaltar) else 5,
                            color="#1570EF" if resaltar else "#344054",
                            weight=3 if resaltar else (2 if transbordo else 1),
                            fill=True, fill_color="#D1E9FF" if resaltar else "white", fill_opacity=1,
                            tooltip=est + ("  ♿ ascensor" if apta else "")).add_to(mapa)

    if marcar:
        for clave, color, icono in (("origen", "green", "play"), ("destino", "red", "flag")):
            est = marcar.get(clave)
            if est:
                folium.Marker(COORDENADAS[est], tooltip=f"{clave.capitalize()}: {est}",
                              icon=folium.Icon(color=color, icon=icono)).add_to(mapa)

    if not hay_ruta:
        return mapa

    puntos = []
    for paso in pasos:
        coords = [COORDENADAS[e] for e in paso["estaciones"]]
        puntos += coords
        if paso["tipo"] == "metro":
            color = LINEAS[paso["linea"]]["color"]
            folium.PolyLine(coords, color=color, weight=9, opacity=0.95).add_to(mapa)
            for e, c in zip(paso["estaciones"], coords):
                folium.CircleMarker(c, radius=6, color=color, weight=3, fill=True, fill_color="white",
                                    fill_opacity=1, tooltip=e).add_to(mapa)
        elif paso["tipo"] == "andar":
            folium.PolyLine(coords, color="#344054", weight=5, dash_array="8 10",
                            tooltip="Tramo andando").add_to(mapa)

    est_ini = consulta["origen"]["estacion"]
    est_fin = consulta["destino"]["estacion"]
    folium.Marker(COORDENADAS[est_ini], tooltip=f"Salida: {est_ini}",
                  icon=folium.Icon(color="green", icon="play")).add_to(mapa)
    folium.Marker(COORDENADAS[est_fin], tooltip=f"Llegada: {est_fin}",
                  icon=folium.Icon(color="red", icon="flag")).add_to(mapa)

    for clave, est in (("origen", est_ini), ("destino", est_fin)):
        direccion = consulta[clave]["direccion"]
        if direccion:
            nombre, lat, lon = direccion
            folium.Marker((lat, lon), tooltip=nombre.split(",")[0],
                          icon=folium.Icon(color="blue", icon="home")).add_to(mapa)
            folium.PolyLine([(lat, lon), COORDENADAS[est]], color="#2E90FA", weight=4,
                            dash_array="4 8").add_to(mapa)
            puntos.append((lat, lon))

    lats = [p[0] for p in puntos]
    lons = [p[1] for p in puntos]
    mapa.fit_bounds([(min(lats), min(lons)), (max(lats), max(lons))], padding=(30, 30))
    return mapa


def mapa_para_elegir(alto):
    para = st.radio("Al hacer clic en una estación del mapa, ponerla como:", ["Origen", "Destino"],
                    key="clic_para", horizontal=True)
    marcar = {}
    if st.session_state.get("modo_origen", "Estación") == "Estación":
        marcar["origen"] = st.session_state["est_origen"]
    if st.session_state.get("modo_destino", "Estación") == "Estación":
        marcar["destino"] = st.session_state["est_destino"]
    salida = st_folium(dibujar_mapa(marcar=marcar, ver_accesibles=st.session_state.get("accesible", False)),
                       height=alto, use_container_width=True,
                       returned_objects=["last_object_clicked", "last_clicked"], key="mapa_elegir")
    salida = salida or {}
    clic = None
    for tipo in ("last_object_clicked", "last_clicked"):
        valor = salida.get(tipo)
        if valor and valor != st.session_state.get(f"ultimo_{tipo}"):
            st.session_state[f"ultimo_{tipo}"] = valor
            clic = clic or valor
    if clic:
        est, metros = estacion_mas_cercana(clic["lat"], clic["lng"])
        if metros <= 1500:
            st.session_state["seleccion_mapa"] = ("origen" if para == "Origen" else "destino", est)
            st.rerun()
        else:
            st.toast("Haz clic más cerca de una estación.")


# MOSTRAR UNA RUTA
def mostrar_ruta(ruta, consulta, clave, aviso=None):
    pasos = generar_pasos(ruta)
    o, d = consulta["origen"], consulta["destino"]

    min_calle_ini = minutos_andando(o["metros"]) if o["direccion"] else 0
    min_calle_fin = minutos_andando(d["metros"]) if d["direccion"] else 0
    llegada = ruta.hora_llegada + min_calle_fin
    total = llegada - (ruta.hora_salida - min_calle_ini)
    paradas = sum(1 for m in ruta.movimientos if m.tipo == "viajar")

    if aviso:
        st.info(aviso)

    c1, c2, c3, c4 = st.columns(4)
    extra_total = f"Llegas a las {texto_hora(llegada)}"
    if min_calle_ini or min_calle_fin:
        extra_total += f" · incluye {min_calle_ini + min_calle_fin:.0f} min desde/hasta la calle"
    c1.markdown(tarjeta("⏱️ Tiempo total", f"{total:.0f} min", extra_total), unsafe_allow_html=True)
    c2.markdown(tarjeta("🔁 Transbordos", ruta.transbordos, "cambios de tren"), unsafe_allow_html=True)
    c3.markdown(tarjeta("🚉 Paradas", paradas, "estaciones recorridas en tren"), unsafe_allow_html=True)
    c4.markdown(tarjeta("🚶 Andando entre estaciones", metros_texto(ruta.metros_andando),
                        "solo con buen tiempo"), unsafe_allow_html=True)
    st.write("")

    col_mapa, col_pasos = st.columns([3, 2], gap="large")
    with col_mapa:
        st_folium(dibujar_mapa(pasos, consulta, ver_accesibles=consulta["accesible"]), height=540,
                  use_container_width=True, returned_objects=[], key=f"mapa_{clave}")
    with col_pasos:
        st.markdown("##### Cómo ir, paso a paso")
        bloques = []
        if o["direccion"]:
            bloques.append(("📍", "#2E90FA",
                            f"Camina desde <b>{html.escape(o['direccion'][0].split(',')[0])}</b> "
                            f"hasta la estación <b>{o['estacion']}</b>.",
                            f"unos {min_calle_ini:.0f} min · llegas a las {texto_hora(ruta.hora_salida)}"))
        for p in pasos:
            texto = p["texto"]
            for id_linea in LINEAS:
                texto = texto.replace(f"<b>{LINEAS[id_linea]['nombre']}</b>", pastilla(id_linea))
            if p["tipo"] == "metro":
                bloques.append(("🚇", LINEAS[p["linea"]]["color"], texto, p["detalle"]))
            elif p["tipo"] == "andar":
                bloques.append(("🚶", "#344054", texto, p["detalle"]))
            else:
                if d["direccion"]:
                    bloques.append(("📍", "#2E90FA",
                                    f"Sal de <b>{d['estacion']}</b> y camina hasta "
                                    f"<b>{html.escape(d['direccion'][0].split(',')[0])}</b>.",
                                    f"unos {min_calle_fin:.0f} min"))
                bloques.append(("🏁", "#12B76A", texto, f"Llegada: {texto_hora(llegada)}"))
        st.markdown("".join(
            f'<div class="paso"><div class="icono" style="background:{color}">{icono}</div>'
            f'<div><div class="texto">{texto}</div><div class="detalle">{detalle}</div></div></div>'
            for icono, color, texto, detalle in bloques), unsafe_allow_html=True)

        dg = ruta.desglose
        st.markdown(
            f'<div class="desglose">🚆 En el tren {dg["tren"]:.0f} min · ⏳ Esperando {dg["espera"]:.0f} min · '
            f'🔁 Cambiando de andén {dg["cambio"]:.0f} min · 🚶 Andando {dg["andar"]:.0f} min<br>'
            f'🧠 A* ha explorado {ruta.nodos_explorados} nodos</div>', unsafe_allow_html=True)


def buscar_ruta(est_o, est_d, salida, modo, andar, acc):
    if salida < PRIMER_TREN:
        ruta = a_estrella(est_o, est_d, salida + 24 * 60, modo, andar, acc)
        if ruta:
            return ruta, None
        ruta = a_estrella(est_o, est_d, PRIMER_TREN, modo, andar, acc)
        if ruta:
            return ruta, (f"🌙 A las {texto_hora(salida)} el metro está cerrado (abre a las {texto_hora(PRIMER_TREN)}). "
                          f"Te enseñamos la ruta con los primeros trenes; el tiempo total cuenta desde las "
                          f"{texto_hora(PRIMER_TREN)}.")
        return None, None
    ruta = a_estrella(est_o, est_d, salida, modo, andar, acc)
    if ruta:
        return ruta, None
    ruta = a_estrella(est_o, est_d, PRIMER_TREN, modo, andar, acc)
    if ruta:
        return ruta, (f"🌙 Hoy ya no quedan trenes para este viaje. "
                      f"Esta es la primera ruta de mañana (desde las {texto_hora(PRIMER_TREN)}).")
    return None, None


# PÁGINA PRINCIPAL
st.markdown('<div class="cabecera"><h1>🚇 Metrorrey · Tu ruta con A*</h1>'
            '<p>Líneas 1, 2 y 3 del metro de Monterrey · Horarios reales · Ruta más rápida y con menos transbordos</p></div>',
            unsafe_allow_html=True)

consulta = st.session_state.get("consulta")

if consulta is None:
    st.markdown("Elige **de dónde sales** y **adónde vas** en la barra de la izquierda o haciendo **clic en el mapa**, "
                "pon la hora del viaje y pulsa **Buscar ruta**.")
    leyenda = " ".join(pastilla(l) for l in LINEAS)
    st.markdown(f"Red de metro: {leyenda} · los círculos más grandes son estaciones de transbordo"
                + (" · en azul, estaciones con ascensor ♿" if accesible else "") + ".",
                unsafe_allow_html=True)
    mapa_para_elegir(560)
else:
    col_titulo, col_boton = st.columns([4, 1])
    col_titulo.markdown(f"### {consulta['origen']['estacion']} → {consulta['destino']['estacion']}")
    col_boton.button("🔄 Nueva búsqueda", on_click=reiniciar, use_container_width=True, key="nueva_principal")
    with st.expander("🗺️ Elegir origen o destino en el mapa"):
        mapa_para_elegir(420)

    est_o = consulta["origen"]["estacion"]
    est_d = consulta["destino"]["estacion"]
    acc = consulta["accesible"]
    hora_pedida = consulta["hora"].hour * 60 + consulta["hora"].minute
    o = consulta["origen"]
    salida = hora_pedida + (minutos_andando(o["metros"]) if o["direccion"] else 0)

    # Tiempo
    tiempo = obtener_tiempo(consulta["fecha"].isoformat(), consulta["hora"].hour)
    andar_ok = consulta["permitir_andar"] and tiempo is not None and tiempo["buen_tiempo"]
    if tiempo is None:
        st.markdown('<div class="tiempo nada">🌡️ <b>No se ha podido consultar el tiempo</b> para ese día '
                    '(Open-Meteo solo da previsión hasta 16 días). La ruta no incluye tramos andando.</div>',
                    unsafe_allow_html=True)
    else:
        prob = f" ({tiempo['prob_lluvia']} % prob.)" if tiempo["prob_lluvia"] is not None else ""
        linea_tiempo = (f"{tiempo['emoji']} <b>{tiempo['texto']}</b> en Monterrey · {tiempo['temperatura']:.0f} °C "
                        f"(sensación {tiempo['sensacion']:.0f} °C) · lluvia {tiempo['lluvia_mm']:.1f} mm{prob}")
        if tiempo["buen_tiempo"]:
            veredicto = ("✅ Hace buen tiempo: se pueden proponer tramos andando entre estaciones."
                         if consulta["permitir_andar"] else "✅ Hace buen tiempo (tramos andando desactivados).")
            clase = "bueno"
        else:
            veredicto = "☂️ No se proponen tramos andando porque " + " y ".join(tiempo["motivos"]) + "."
            clase = "malo"
        st.markdown(f'<div class="tiempo {clase}">{linea_tiempo}<br>{veredicto}</div>', unsafe_allow_html=True)

    if acc:
        st.info("♿ **Modo accesible:** solo se sube, se baja o se cambia de línea en andenes con ascensor confirmado. "
                "Ahora mismo: las 8 estaciones propias de la Línea 3 y San Nicolás, Universidad, Niños Héroes y "
                "Regina (Línea 2). En la Línea 1 no hay ninguno confirmado. Entre la Línea 2 y la 3 no hace falta "
                "ascensor: en General I. Zaragoza el tren sigue de una línea a otra.")

    if est_o == est_d:
        st.info("La salida y la llegada son la misma estación: ¡no hace falta coger el metro! 🙂")
    else:
        rapida, aviso_r = buscar_ruta(est_o, est_d, salida, "rapida", andar_ok, acc)
        if andar_ok:
            rapida_metro, aviso_m = buscar_ruta(est_o, est_d, salida, "rapida", False, acc)
        else:
            rapida_metro, aviso_m = rapida, aviso_r
        menos, aviso_t = buscar_ruta(est_o, est_d, salida, "transbordos", False, acc)

        if rapida is None:
            if acc:
                cerca = lambda e: min((x for x in TODAS_LAS_ESTACIONES if estacion_accesible(x)),
                                      key=lambda x: distancia_entre_puntos(COORDENADAS[e], COORDENADAS[x]))
                problemas = [f"**{e}** no tiene ascensor confirmado (la accesible más cercana es **{cerca(e)}**)"
                             for e in (est_o, est_d) if not estacion_accesible(e)]
                texto = ("No hay ninguna ruta accesible confirmada para este viaje. "
                         + ("; ".join(problemas) + ". " if problemas else "")
                         + "En la Línea 1 no hay ningún andén con ascensor confirmado, así que no se puede "
                           "subir, bajar ni hacer transbordo en ella.")
                st.error(texto)
            else:
                st.error("No hay ninguna ruta para este viaje (no quedan trenes).")
        else:
            nombres = ["⚡ Más rápida", "🔁 Menos transbordos"]
            anda_algo = (andar_ok and rapida_metro is not None
                         and rapida.hora_llegada < rapida_metro.hora_llegada - 0.5)
            if andar_ok and not anda_algo and rapida_metro is not None:
                rapida, aviso_r = rapida_metro, aviso_m
            if anda_algo:
                nombres.append("🚇 Más rápida sin andar")
            pestanas = st.tabs(nombres)

            with pestanas[0]:
                aviso = aviso_r
                if andar_ok and not anda_algo:
                    aviso = (aviso + "\n\n" if aviso else "") + \
                        "Hace buen tiempo, pero en este trayecto andar entre estaciones no te haría llegar antes."
                elif anda_algo:
                    ahorro = rapida_metro.hora_llegada - rapida.hora_llegada
                    aviso = (aviso + "\n\n" if aviso else "") + \
                        f"🚶 Andando un tramo llegas unos {ahorro:.0f} min antes que solo en metro."
                mostrar_ruta(rapida, consulta, "rapida", aviso)
            with pestanas[1]:
                if menos is None:
                    st.warning("No se ha encontrado una ruta solo en metro para este viaje.")
                else:
                    aviso = aviso_t
                    if misma_ruta(menos, rapida_metro):
                        aviso = (aviso + "\n\n" if aviso else "") + (
                            "Esta ruta coincide con la más rápida sin andar." if anda_algo
                            else "Esta ruta coincide con la más rápida.")
                    mostrar_ruta(menos, consulta, "menos", aviso)
            if anda_algo:
                with pestanas[2]:
                    mostrar_ruta(rapida_metro, consulta, "metro", aviso_m)

with st.expander("ℹ️ Cómo calcula la ruta (A*) y de dónde salen los datos"):
    st.markdown("""
**A\\*** elige siempre el nodo con menor **f(n) = g(n) + h(n)**:

- **Nodo**: una estación + la línea y el sentido del tren en el que vas (o "sin tren" si aún no te has subido).
- **g(n)**: minutos desde la hora de salida = minutos de tren según el horario + espera hasta el siguiente tren
  (según el horario) + minutos de transbordo + minutos andando.
  En la ruta de **menos transbordos** se suma además una penalización muy grande por cada tren que coges,
  así gana siempre la que tiene menos cambios y, si empatan, la que llega antes.
- **h(n)**: distancia en línea recta hasta el destino ÷ velocidad del tramo de tren más rápido.
  Nunca sobreestima el tiempo real (es **admisible**), así que A\\* encuentra la ruta óptima.
- **Andar** (solo con buen tiempo y en la ruta más rápida): distancia en línea recta × 1,3 a 5 km/h, + 2 min para salir y entrar.
- **General I. Zaragoza**: no es un transbordo. El tren de la Línea 2 sigue como Línea 3 (y al revés), así que no te bajas, pero espera parado hasta su hora de salida.
- **Ruta accesible**: solo se usan andenes con ascensor confirmado para subir, bajar o cambiar de línea.
""")
    st.markdown("**Fuentes de datos**\n\n" + "\n".join(f"- {f}" for f in FUENTES))
