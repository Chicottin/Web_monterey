# Qué hace cada programa

app.py: La página web: barra lateral (origen, destino, hora), mapa, resultado y pasos. **Es el que se arranca.**
astar.py: El algoritmo A*: busca la ruta más rápida y la de menos transbordos, y la convierte en pasos fáciles de leer.
datos.py: Todos los datos: estaciones, coordenadas, horarios, transbordos, ascensores y fuentes. Si hay que cambiar un dato, se cambia aquí.
servicios.py: Lo que se pide a internet, el tiempo en Monterrey (Open-Meteo) y buscar calles (OpenStreetMap).
pruebas.py: Saca varias rutas de ejemplo en la terminal, sin abrir la web.
requirements.txt:  Lista de librerías que hay que instalar.

## Cómo ejecutarlo (Windows)

## La primera vez

1. Abre la powershell en la carpeta descomprimida de Monterrey (o llega a través de cd)

2. Como Windows bloquea los scripts por defecto y activar el entorno virtual (.venv\Scripts\activate) necesita ejecutar uno, 
usamos este comando: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

2. Crea un entorno virtual (una carpeta con las librerías del proyecto): python -m venv .venv

3. Actívalo el entorno virtual con: .venv\Scripts\activate

5. Instala las librerías: pip install -r requirements.txt

6. Arranca la web: streamlit run app.py (si te pide email pulsa enter y ya)

7. Para pararla: en la terminal pulsa **Ctrl + C**.

## Las siguientes veces

Como ya no hay q instalar nada solo hay q activar el entorno (.venv\Scripts\activate) y arrancar la web (streamlit run app.py).

### Ver rutas de ejemplo sin la web

Con el entorno activado: python pruebas.py