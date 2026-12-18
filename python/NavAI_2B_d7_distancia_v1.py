"""
NavAI - D7: cálculo de la distancia con la profundidad (Intel RealSense D4xx)

Mejora respecto al D4: la distancia ya no sale de un solo píxel. Se toma la
MEDIANA de la zona central de la caja (el 50 % central en ancho y alto),
quitando los píxeles sin dato (0) y los que están fuera de rango. Además se
filtra en el tiempo con la mediana de los últimos 10 fotogramas.

Uso:
    python NavAI_2B_d7_distancia_v1.py

Controles:
- Arrastra con el ratón (en la imagen de color o en la de profundidad)
  para dibujar la caja alrededor del objeto (por ejemplo, la mochila).
- R: volver a la caja por defecto (centro de la imagen).
- G: guardar la medida actual en pruebas/ensayo_d7.csv (para el ensayo).
- Q o ESC: salir.

Criterio D7: error medio <= 10 cm en 5 distancias entre 0,5 y 3 m.
"""

import csv
import os
import sys
from collections import deque
from datetime import datetime

import numpy as np
import cv2

try:
    import pyrealsense2 as rs
except ImportError:
    print("ERROR: no está instalado pyrealsense2.")
    print("Ejecuta: pip install -r requirements.txt")
    sys.exit(1)


ANCHO, ALTO, FPS = 640, 480, 30
VENTANA = "NavAI D7 - Distancia (arrastra = caja, G = guardar, R = reset, Q = salir)"

D_MIN, D_MAX = 0.15, 6.0      # rango válido en metros
FRACCION_CENTRAL = 0.5        # se usa el 50 % central de la caja
N_FILTRO = 10                 # fotogramas para la mediana temporal
MIN_VALIDOS = 0.30            # si hay menos del 30 % de píxeles válidos -> "sin dato"

CARPETA_PRUEBAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pruebas")
CSV_ENSAYO = os.path.join(CARPETA_PRUEBAS, "ensayo_d7.csv")

CAJA_DEFECTO = (ANCHO // 2 - 60, ALTO // 2 - 60, ANCHO // 2 + 60, ALTO // 2 + 60)

estado = {
    "caja": CAJA_DEFECTO,  # (x1, y1, x2, y2)
    "arrastrando": False,
    "inicio": None,
    "actual": None,
}
historial = deque(maxlen=N_FILTRO)


def limitar(x, y):
    x = x % ANCHO  # vale tanto para la mitad de color como para la de profundidad
    return max(0, min(ANCHO - 1, x)), max(0, min(ALTO - 1, y))


def al_usar_raton(evento, x, y, flags, param):
    if evento == cv2.EVENT_LBUTTONDOWN:
        estado["arrastrando"] = True
        estado["inicio"] = limitar(x, y)
        estado["actual"] = estado["inicio"]
    elif evento == cv2.EVENT_MOUSEMOVE and estado["arrastrando"]:
        estado["actual"] = limitar(x, y)
    elif evento == cv2.EVENT_LBUTTONUP and estado["arrastrando"]:
        estado["arrastrando"] = False
        (x1, y1), (x2, y2) = estado["inicio"], limitar(x, y)
        x1, x2 = sorted((x1, x2))
        y1, y2 = sorted((y1, y2))
        if x2 - x1 >= 10 and y2 - y1 >= 10:   # ignorar clics sueltos
            estado["caja"] = (x1, y1, x2, y2)
            historial.clear()


def zona_central(caja):
    x1, y1, x2, y2 = caja
    margen_x = int((x2 - x1) * (1 - FRACCION_CENTRAL) / 2)
    margen_y = int((y2 - y1) * (1 - FRACCION_CENTRAL) / 2)
    return x1 + margen_x, y1 + margen_y, x2 - margen_x, y2 - margen_y


def distancia_caja(prof_m, caja):
    """Mediana de la zona central de la caja. Devuelve
    (distancia_m, desviacion_m, porcentaje_validos)."""
    zx1, zy1, zx2, zy2 = zona_central(caja)
    zona = prof_m[zy1:zy2 + 1, zx1:zx2 + 1]
    validos = zona[(zona > D_MIN) & (zona < D_MAX)]
    pct = validos.size / max(zona.size, 1)
    if validos.size == 0 or pct < MIN_VALIDOS:
        return 0.0, 0.0, pct
    return float(np.median(validos)), float(np.std(validos)), pct


def guardar_medida(d_filtrada, d_frame, d_pixel, desv, pct):
    os.makedirs(CARPETA_PRUEBAS, exist_ok=True)
    nuevo = not os.path.exists(CSV_ENSAYO)
    with open(CSV_ENSAYO, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        if nuevo:
            w.writerow(["n", "fecha_hora", "distancia_mediana_m", "mediana_frame_m",
                        "pixel_central_m", "desviacion_cm", "pixeles_validos_%", "caja"])
            n = 1
        else:
            with open(CSV_ENSAYO, encoding="utf-8") as g:
                n = sum(1 for _ in g)  # cabecera + filas -> siguiente número
        w.writerow([n, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    f"{d_filtrada:.3f}".replace(".", ","),
                    f"{d_frame:.3f}".replace(".", ","),
                    f"{d_pixel:.3f}".replace(".", ","),
                    f"{desv * 100:.1f}".replace(".", ","),
                    f"{pct * 100:.0f}", str(estado["caja"])])
    return n


def texto(img, t, pos, color=(255, 255, 255), escala=0.6):
    cv2.putText(img, t, pos, cv2.FONT_HERSHEY_SIMPLEX, escala, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, t, pos, cv2.FONT_HERSHEY_SIMPLEX, escala, color, 2, cv2.LINE_AA)


def dibujar_caja(img, caja):
    x1, y1, x2, y2 = caja
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
    zx1, zy1, zx2, zy2 = zona_central(caja)
    cv2.rectangle(img, (zx1, zy1), (zx2, zy2), (0, 255, 255), 1)
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    cv2.drawMarker(img, (cx, cy), (0, 0, 255), cv2.MARKER_CROSS, 12, 2)


def main():
    ctx = rs.context()
    if len(ctx.query_devices()) == 0:
        print("ERROR: no se detecta ninguna cámara RealSense.")
        print("Conéctala a un puerto USB 3 (azul) y vuelve a intentarlo.")
        sys.exit(1)

    nombre = ctx.query_devices()[0].get_info(rs.camera_info.name)
    print(f"Cámara detectada: {nombre}")

    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.depth, ANCHO, ALTO, rs.format.z16, FPS)
    config.enable_stream(rs.stream.color, ANCHO, ALTO, rs.format.bgr8, FPS)
    try:
        perfil = pipeline.start(config)
    except RuntimeError as e:
        print("ERROR al iniciar la cámara:", e)
        print("Comprueba que está en un USB 3 y que ningún otro programa la está usando.")
        sys.exit(1)

    escala = perfil.get_device().first_depth_sensor().get_depth_scale()  # m por unidad
    alinear = rs.align(rs.stream.color)
    colorear = rs.colorizer()

    cv2.namedWindow(VENTANA)
    cv2.setMouseCallback(VENTANA, al_usar_raton)
    print("Dibuja la caja arrastrando con el ratón. G = guardar medida, Q = salir.")
    aviso, aviso_hasta = "", 0

    try:
        while True:
            frames = alinear.process(pipeline.wait_for_frames())
            profundidad = frames.get_depth_frame()
            color = frames.get_color_frame()
            if not profundidad or not color:
                continue

            prof_m = np.asanyarray(profundidad.get_data()).astype(np.float32) * escala
            img_color = np.asanyarray(color.get_data()).copy()
            img_prof = np.asanyarray(colorear.colorize(profundidad).get_data()).copy()

            caja = estado["caja"]
            d_frame, desv, pct = distancia_caja(prof_m, caja)
            if d_frame > 0:
                historial.append(d_frame)
            d_filtrada = float(np.median(historial)) if historial else 0.0

            cx, cy = (caja[0] + caja[2]) // 2, (caja[1] + caja[3]) // 2
            d_pixel = float(prof_m[cy, cx])  # lo que daba el método de un solo píxel

            for img in (img_color, img_prof):
                dibujar_caja(img, caja)
                if estado["arrastrando"] and estado["inicio"] and estado["actual"]:
                    cv2.rectangle(img, estado["inicio"], estado["actual"], (255, 0, 255), 1)

            if d_filtrada > 0 and d_frame > 0:
                t = f"{d_filtrada:.2f} m ({d_filtrada * 100:.0f} cm)"
                col = (0, 255, 0)
            else:
                t, col = "sin dato", (0, 0, 255)
            texto(img_color, t, (caja[0], max(caja[1] - 10, 25)), col, 0.8)

            texto(img_color, f"Mediana zona central: {d_frame:.3f} m", (10, 25), (0, 255, 255))
            texto(img_color, f"Pixel central (D4): {d_pixel:.3f} m", (10, 50), (200, 200, 200))
            texto(img_color, f"Desviacion: {desv * 100:.1f} cm  Validos: {pct * 100:.0f} %",
                  (10, 75), (200, 200, 200))
            texto(img_prof, "Profundidad", (10, 25))
            texto(img_prof, nombre, (10, ALTO - 15), (200, 200, 200))

            if aviso and cv2.getTickCount() < aviso_hasta:
                texto(img_color, aviso, (10, ALTO - 15), (0, 255, 0))

            cv2.imshow(VENTANA, np.hstack((img_color, img_prof)))
            tecla = cv2.waitKey(1) & 0xFF
            if tecla in (ord("q"), ord("Q"), 27):
                break
            if tecla in (ord("r"), ord("R")):
                estado["caja"] = CAJA_DEFECTO
                historial.clear()
            if tecla in (ord("g"), ord("G")):
                if d_filtrada > 0:
                    n = guardar_medida(d_filtrada, d_frame, d_pixel, desv, pct)
                    aviso = f"Medida {n} guardada: {d_filtrada:.3f} m"
                    print(aviso, "->", CSV_ENSAYO)
                else:
                    aviso = "No se guarda: sin dato"
                aviso_hasta = cv2.getTickCount() + 2 * cv2.getTickFrequency()
            if cv2.getWindowProperty(VENTANA, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        pipeline.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
