"""
NavAI 2B - D5: YOLOv8n preentrenado en directo con la Intel RealSense.

Que hace:
  - Detecta en directo SOLO las clases "person" y "backpack" (YOLOv8n preentrenado, COCO).
  - Con la RealSense muestra la distancia (m) a cada objeto detectado.
  - Clic en la imagen -> mide la distancia a ese punto y la apunta en evidencias/d4_medidas.csv
    (para comparar con la cinta metrica: prueba del D4).
  - Pixela las caras (y la zona de la cabeza de cada "person") en pantalla y en las capturas.
  - Tecla S -> guarda una captura con cajas y clases en evidencias/ (objetivo: 10 capturas).
  - Muestra las imagenes por segundo (FPS) y al salir las guarda en evidencias/fps_portatil.txt (R3).

Instalacion (una vez):
    pip install ultralytics pyrealsense2 opencv-python numpy
    (la primera vez se descarga solo el modelo yolov8n.pt, hace falta internet)

Uso:
    python NavAI_2B_d5_yolo_vivo.py            -> RealSense (si no la encuentra, usa la webcam)
    python NavAI_2B_d5_yolo_vivo.py --webcam   -> fuerza la webcam (sin distancias)
    python NavAI_2B_d5_yolo_vivo.py --todos    -> detecta todos los objetos (persona, silla, movil...)

Teclas:
    S  -> guardar captura         P -> pixelado de caras on/off (solo para pruebas, NO para GitHub)
    C  -> borrar puntos medidos   Q / ESC -> salir
    T  -> cambiar entre 'solo person/backpack' y 'todos los objetos' (nombres en espanol)
    G  -> cambiar de modelo: yolov8n -> yolo11n (detecta mejor mochilas) -> yolo11s (aun mejor, mas lento)
    M / N -> umbral de la mochila mas alto / mas bajo
    +  -> mas exigente (menos falsos 'person')   -  -> menos exigente
"""

import argparse
import csv
import os
import platform
import sys
import time
from datetime import datetime

import cv2
import numpy as np

try:
    from ultralytics import YOLO
except ImportError:
    print("Falta Ultralytics. Instala con:  pip install ultralytics")
    input("Pulsa Enter para salir...")
    sys.exit(1)

VENTANA = "NavAI - YOLOv8n en directo (person / backpack)"
CLASES = ("person", "backpack")
COLORES = {"person": (0, 200, 0), "backpack": (0, 140, 255)}
ES = {
    "person": "persona", "bicycle": "bicicleta", "car": "coche", "motorcycle": "moto", "airplane": "avion",
    "bus": "autobus", "train": "tren", "truck": "camion", "boat": "barco", "traffic light": "semaforo",
    "fire hydrant": "boca de incendios", "stop sign": "senal de stop", "parking meter": "parquimetro",
    "bench": "banco", "bird": "pajaro", "cat": "gato", "dog": "perro", "horse": "caballo", "sheep": "oveja",
    "cow": "vaca", "elephant": "elefante", "bear": "oso", "zebra": "cebra", "giraffe": "jirafa",
    "backpack": "mochila", "umbrella": "paraguas", "handbag": "bolso", "tie": "corbata", "suitcase": "maleta",
    "frisbee": "frisbi", "skis": "esquis", "snowboard": "snowboard", "sports ball": "pelota",
    "kite": "cometa", "baseball bat": "bate", "baseball glove": "guante", "skateboard": "monopatin",
    "surfboard": "tabla de surf", "tennis racket": "raqueta", "bottle": "botella", "wine glass": "copa",
    "cup": "taza", "fork": "tenedor", "knife": "cuchillo", "spoon": "cuchara", "bowl": "bol",
    "banana": "platano", "apple": "manzana", "sandwich": "bocadillo", "orange": "naranja",
    "broccoli": "brocoli", "carrot": "zanahoria", "hot dog": "perrito caliente", "pizza": "pizza",
    "donut": "donut", "cake": "tarta", "chair": "silla", "couch": "sofa", "potted plant": "planta",
    "bed": "cama", "dining table": "mesa", "toilet": "vater", "tv": "television", "laptop": "portatil",
    "mouse": "raton", "remote": "mando", "keyboard": "teclado", "cell phone": "movil",
    "microwave": "microondas", "oven": "horno", "toaster": "tostadora", "sink": "fregadero",
    "refrigerator": "nevera", "book": "libro", "clock": "reloj", "vase": "jarron", "scissors": "tijeras",
    "teddy bear": "peluche", "hair drier": "secador", "toothbrush": "cepillo de dientes",
}


def color_clase(nombre, idx):
    if nombre in COLORES:
        return COLORES[nombre]
    rng = np.random.default_rng(idx * 7 + 3)
    return tuple(int(v) for v in rng.integers(60, 230, 3))

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidencias")
ANCHO, ALTO, FPS_CAM = 640, 480, 30

puntos = []  # (x, y, distancia_m o None)


# ----------------------------------------------------------------------------- camara
class Camara:
    """Abre la RealSense (color + profundidad alineada). Si no hay, abre la webcam."""

    def __init__(self, forzar_webcam=False):
        self.rs = None
        self.depth = None
        self.escala = 0.001
        if not forzar_webcam and self._abrir_realsense():
            self.tipo = "RealSense"
        else:
            self._abrir_webcam()
            self.tipo = "Webcam (sin distancia)"

    def _abrir_realsense(self):
        try:
            import pyrealsense2 as rs
        except ImportError:
            print("pyrealsense2 no instalado -> uso la webcam.  (pip install pyrealsense2)")
            return False
        try:
            self.rs = rs
            self.pipe = rs.pipeline()
            cfg = rs.config()
            cfg.enable_stream(rs.stream.color, ANCHO, ALTO, rs.format.bgr8, FPS_CAM)
            cfg.enable_stream(rs.stream.depth, ANCHO, ALTO, rs.format.z16, FPS_CAM)
            perfil = self.pipe.start(cfg)
            self.escala = perfil.get_device().first_depth_sensor().get_depth_scale()
            self.align = rs.align(rs.stream.color)
            for _ in range(15):  # deja que se ajuste la exposicion
                self.pipe.wait_for_frames()
            print("RealSense abierta.")
            return True
        except Exception as e:
            print(f"No se pudo abrir la RealSense ({e}) -> uso la webcam.")
            self.rs = None
            return False

    def _abrir_webcam(self):
        backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
        for i in range(3):
            cap = cv2.VideoCapture(i, backend)
            if cap.isOpened() and cap.read()[0]:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                self.cap = cap
                print(f"Webcam abierta (indice {i}).")
                return
            cap.release()
        print("No se encuentra ninguna camara. Cierra Teams/Zoom y vuelve a probar.")
        input("Pulsa Enter para salir...")
        sys.exit(1)

    def leer(self):
        if self.rs:
            frames = self.align.process(self.pipe.wait_for_frames())
            c, d = frames.get_color_frame(), frames.get_depth_frame()
            if not c or not d:
                return None
            self.depth = np.asanyarray(d.get_data())
            return np.asanyarray(c.get_data()).copy()
        ok, frame = self.cap.read()
        return frame if ok else None

    def distancia_punto(self, x, y, r=3):
        """Distancia (m) en un punto: mediana de un cuadradito de 7x7 px, ignorando ceros."""
        if self.depth is None:
            return None
        h, w = self.depth.shape
        zona = self.depth[max(0, y - r):min(h, y + r + 1), max(0, x - r):min(w, x + r + 1)]
        zona = zona[zona > 0]
        return float(np.median(zona)) * self.escala if zona.size else None

    def distancia_caja(self, x1, y1, x2, y2):
        """Distancia (m) a un objeto: mediana de la parte central de la caja."""
        if self.depth is None:
            return None
        cx1, cx2 = x1 + (x2 - x1) // 3, x2 - (x2 - x1) // 3
        cy1, cy2 = y1 + (y2 - y1) // 3, y2 - (y2 - y1) // 3
        zona = self.depth[cy1:cy2, cx1:cx2]
        zona = zona[zona > 0]
        return float(np.median(zona)) * self.escala if zona.size else None

    def cerrar(self):
        if self.rs:
            self.pipe.stop()
        else:
            self.cap.release()


# ----------------------------------------------------------------------------- privacidad
CARAS = None
try:  # en OpenCV 5 puede no venir el detector de caras; entonces solo se pixela la cabeza
    _c = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    if not _c.empty():
        CARAS = _c
except Exception:
    pass


def pixelar(img, x1, y1, x2, y2, bloques=8):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
    if x2 - x1 < 2 or y2 - y1 < 2:
        return
    roi = img[y1:y2, x1:x2]
    peq = cv2.resize(roi, (bloques, bloques), interpolation=cv2.INTER_LINEAR)
    img[y1:y2, x1:x2] = cv2.resize(peq, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)


def quitar_caras(img, personas):
    if CARAS is not None:
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        for (x, y, w, h) in CARAS.detectMultiScale(gris, 1.1, 5, minSize=(40, 40)):
            m = int(0.25 * w)
            pixelar(img, x - m, y - m, x + w + m, y + h + m)
    # Por seguridad: zona de la cabeza (parte de arriba de cada caja "person")
    H = img.shape[0]
    for (x1, y1, x2, y2) in personas:
        # persona cerca de la camara (caja alta) -> la cara queda mas abajo: pixelar la mitad de arriba
        frac = 0.55 if (y2 - y1) > 0.6 * H else 0.30
        pixelar(img, x1, y1, x2, y1 + int(frac * (y2 - y1)), bloques=10)


# ----------------------------------------------------------------------------- dibujo
def texto(img, msg, pos, escala=0.6, color=(255, 255, 255), fondo=(0, 0, 0)):
    (w, h), base = cv2.getTextSize(msg, cv2.FONT_HERSHEY_SIMPLEX, escala, 2)
    x, y = pos
    cv2.rectangle(img, (x - 4, y - h - 6), (x + w + 4, y + base + 2), fondo, -1)
    cv2.putText(img, msg, (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, color, 2, cv2.LINE_AA)


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--webcam", action="store_true", help="usar la webcam en vez de la RealSense")
    ap.add_argument("--todos", action="store_true", help="detectar todos los objetos (80 clases)")
    ap.add_argument("--modelo", default="yolov8n", choices=["yolov8n", "yolo11n", "yolo11s"], help="modelo al arrancar")
    ap.add_argument("--sin-pixelado", action="store_true", help="no pixelar caras (solo pruebas, capturas desactivadas)")
    ap.add_argument("--conf_mochila", type=float, default=0.20, help="confianza minima para backpack")
    ap.add_argument("--conf", type=float, default=0.65, help="confianza minima (0-1)")
    args = ap.parse_args()

    os.makedirs(CARPETA, exist_ok=True)
    LISTA_MODELOS = ["yolov8n", "yolo11n", "yolo11s"]
    nombre_modelo = args.modelo
    print(f"Cargando {nombre_modelo} (la primera vez se descarga)...")
    modelos = {nombre_modelo: YOLO(nombre_modelo + ".pt")}
    modelo = modelos[nombre_modelo]
    ids_navai = [i for i, n in modelo.names.items() if n in CLASES]  # person=0, backpack=24

    cam = Camara(args.webcam)
    csv_d4 = os.path.join(CARPETA, "d4_medidas.csv")
    if not os.path.exists(csv_d4):
        with open(csv_d4, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["fecha_hora", "x_px", "y_px", "distancia_realsense_m",
                                    "distancia_cinta_m (rellenar a mano)", "error_m"])

    def clic(evento, x, y, flags, param):
        if evento == cv2.EVENT_LBUTTONDOWN:
            d = cam.distancia_punto(x, y)
            puntos.append((x, y, d))
            del puntos[:-6]
            if d is not None:
                print(f"Punto ({x},{y}) -> {d:.3f} m  (apuntado en d4_medidas.csv)")
                with open(csv_d4, "a", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                            x, y, f"{d:.3f}", "", ""])
            else:
                print(f"Punto ({x},{y}) -> sin dato de profundidad")

    cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(VENTANA, clic)

    pixelado = not args.sin_pixelado
    conf_min = args.conf
    conf_mochila = args.conf_mochila
    todos = args.todos
    n_capt = len([f for f in os.listdir(CARPETA) if f.startswith("NavAI_d5_captura_")])
    fps, t_ant, n = 0.0, time.time(), 0
    historial_fps = []

    while True:
        frame = cam.leer()
        if frame is None:
            continue

        res = modelo(frame, classes=None if todos else ids_navai, conf=min(conf_min, conf_mochila), verbose=False)[0]
        detecciones = []
        for b in res.boxes:
            x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
            cid = int(b.cls[0])
            nombre = modelo.names[cid]
            c = float(b.conf[0])
            # la mochila tiene su propio umbral (YOLOv8n le da confianzas bajas)
            if c < (conf_mochila if nombre == "backpack" else conf_min):
                continue
            # descartar cajas muy pequenas (suelen ser falsos positivos), salvo mochilas
            if nombre != "backpack" and (x2 - x1) * (y2 - y1) < 0.01 * frame.shape[0] * frame.shape[1]:
                continue
            detecciones.append((nombre, cid, float(b.conf[0]), x1, y1, x2, y2,
                                cam.distancia_caja(x1, y1, x2, y2)))

        vista = frame.copy()
        if pixelado:
            quitar_caras(vista, [(x1, y1, x2, y2) for (nm, _, _, x1, y1, x2, y2, _) in detecciones
                                 if nm == "person"])

        for nombre, cid, conf, x1, y1, x2, y2, d in detecciones:
            col = color_clase(nombre, cid)
            cv2.rectangle(vista, (x1, y1), (x2, y2), col, 3)
            visible = ES.get(nombre, nombre) if todos else nombre
            etiqueta = f"{visible} {conf:.2f}" + (f" | {d:.2f} m" if d else "")
            texto(vista, etiqueta, (x1 + 4, max(y1 - 8, 18)), 0.6, (255, 255, 255), col)

        for x, y, d in puntos:
            cv2.drawMarker(vista, (x, y), (0, 255, 255), cv2.MARKER_CROSS, 24, 2)
            texto(vista, f"{d:.3f} m" if d else "sin dato", (x + 12, y - 10), 0.55, (0, 255, 255))

        ahora = time.time()
        dt, t_ant = ahora - t_ant, ahora
        if dt > 0:
            fps = 1 / dt if fps == 0 else 0.9 * fps + 0.1 / dt
        n += 1
        if n > 30:
            historial_fps.append(fps)

        texto(vista, f"FPS: {fps:4.1f}", (10, 28), 0.8, (0, 255, 0))
        texto(vista, f"{cam.tipo} | {nombre_modelo} (G) | {'TODOS los objetos' if todos else 'solo person/backpack'} (T)", (10, 58), 0.45)
        texto(vista, f"conf person {conf_min:.2f} (+/-) | conf mochila {conf_mochila:.2f} (M/N) | caras pix.: {'SI' if pixelado else 'NO'}", (10, 82), 0.45)
        texto(vista, f"S: captura ({n_capt}/10) | Clic: medir | C: borrar | Q: salir",
              (10, vista.shape[0] - 12), 0.5)
        cv2.imshow(VENTANA, vista)

        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), ord("Q"), 27):
            break
        if k in (ord("c"), ord("C")):
            puntos.clear()
        if k in (ord("g"), ord("G")):
            nombre_modelo = LISTA_MODELOS[(LISTA_MODELOS.index(nombre_modelo) + 1) % len(LISTA_MODELOS)]
            if nombre_modelo not in modelos:
                print(f"Cargando {nombre_modelo} (la primera vez se descarga)...")
                modelos[nombre_modelo] = YOLO(nombre_modelo + ".pt")
            modelo = modelos[nombre_modelo]
            print(f"Modelo: {nombre_modelo}")
        if k in (ord("m"), ord("M")):
            conf_mochila = min(0.90, conf_mochila + 0.05)
        if k in (ord("n"), ord("N")):
            conf_mochila = max(0.05, conf_mochila - 0.05)
        if k in (ord("t"), ord("T")):
            todos = not todos
        if k in (ord("+"), ord("=")):
            conf_min = min(0.95, conf_min + 0.05)
        if k in (ord("-"), ord("_")):
            conf_min = max(0.20, conf_min - 0.05)
        if k in (ord("p"), ord("P")):
            pixelado = not pixelado
        if k in (ord("s"), ord("S")):
            if not pixelado:
                print("Activa el pixelado (P) antes de guardar: nada de caras en GitHub.")
            else:
                n_capt += 1
                ruta = os.path.join(CARPETA, f"NavAI_d5_captura_{n_capt:02d}.jpg")
                cv2.imwrite(ruta, vista)
                print(f"Captura guardada: {ruta}")
        if n > 60 and cv2.getWindowProperty(VENTANA, cv2.WND_PROP_AUTOSIZE) < 0:
            break

    cam.cerrar()
    cv2.destroyAllWindows()

    if historial_fps:
        arr = np.array(historial_fps)
        info = (f"NavAI 2B - D5 YOLO en directo (ultimo modelo usado: {nombre_modelo})\n"
                f"Fecha: {datetime.now():%Y-%m-%d %H:%M}\n"
                f"Camara: {cam.tipo}  ({ANCHO}x{ALTO})\n"
                f"Equipo: {platform.node()} | {platform.processor()} | {platform.system()} {platform.release()}\n"
                f"Python {platform.python_version()} | OpenCV {cv2.__version__}\n"
                f"FPS media: {arr.mean():.1f} | minima: {arr.min():.1f} | maxima: {arr.max():.1f} "
                f"({len(arr)} imagenes medidas)\n\n")
        with open(os.path.join(CARPETA, "fps_portatil.txt"), "a", encoding="utf-8") as f:
            f.write(info)
        print("\n" + info + "Guardado en evidencias/fps_portatil.txt")
    input("Pulsa Enter para cerrar...")


if __name__ == "__main__":
    main()
