# NavAI · Documentación técnica v1 (D12)

| Dato | Valor |
| --- | --- |
| Proyecto | NavAI · Visión 3D para un robot móvil que vigila el pasillo |
| Grupo | 2.º CFGS Automatización y Robótica Industrial · 2B · IES Antonio Machado |
| Autores | Alexandro Petretchi Atodiresei (arquitectura) · Ahmed Kadoussi (tabla de variables) |
| Documento | D12 · NavAI_2B_doc_tecnica_v1 (E5 de la guía) |
| Versión y fecha | v1 · 18/12/2026 |
| Hito | H4 (22/12/2026) · puerta P1 |
| Documentos relacionados | D1 diagrama de bloques · D3 riesgos · D10 temas MQTT · D11 panel Node-RED |

## 1. Qué es NavAI, en dos frases
NavAI son "los ojos" del robot móvil Omron LD-90 del instituto. Una cámara 3D detecta personas y mochilas en el pasillo, mide a qué distancia están, envía un aviso a un panel y, en el Nivel 2, para el robot si alguien está demasiado cerca.

**Lo que NavAI no es:** no es una función de seguridad. El LD-90 se protege con su propio escáner láser de seguridad, que no se toca. NavAI solo añade avisos y, como mucho, una parada de servicio.

## 2. Arquitectura

### 2.1 La cadena, de principio a fin

```
 [1] Cámara RealSense D435
      │  imagen en color + profundidad · USB 3 · 640 × 480 a 30 img/s
      ▼
 [2] Portátil a bordo · Python
      │  YOLO detecta la clase · la profundidad da la distancia
      │  JSON {clase, distancia_m, hora} · MQTT sobre TCP, puerto 1883
      ▼
 [3] Broker Mosquitto
      │  reparte el mensaje a todos los suscritos a navai/2b/#
      ▼
 [4] Node-RED  ──►  [5] Panel web (Dashboard)  ·  http://<portátil>:1880/dashboard/navai
      │
      └─(Nivel 2)─►  [6] Omron LD-90 · órdenes ARCL (TCP) «parar» / «reanudar»
```

La figura completa está en el D1 (`doc/NavAI_2B_diagrama_bloques_v1.pdf`), que además incluye la parte fuera de línea del Nivel 2 (fotos, etiquetado y entrenamiento del modelo propio en el PC del aula).

### 2.2 Los bloques

| N.º | Bloque | Equipo o programa | Qué hace | Recibe | Entrega | Responsable | Estado a 18/12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Cámara 3D | Intel RealSense **D435** (sin IMU; la guía cita la D435i) | Saca dos imágenes a la vez: color y profundidad | Luz de la escena | Imagen en color y mapa de profundidad por USB 3 | Ahmed | Funciona desde Python (D4) |
| 2 | Detección | Portátil (Intel Core i5, sin GPU NVIDIA) · Python 3 · Ultralytics YOLO · OpenCV | Encuentra personas y mochilas y dibuja su caja | Imagen en color | Clase, confianza y caja de cada objeto | Ahmed | Detección en vivo (D5) |
| 3 | Distancia | Python · pyrealsense2 · NumPy | Calcula a qué distancia está cada objeto: mediana de la zona central de su caja, filtrada con 10 fotogramas | Caja + mapa de profundidad | Distancia en metros | Ahmed | Programa hecho; falta el ensayo con cinta (D7) |
| 4 | Publicación | Python · cliente MQTT (paho-mqtt) | Monta el JSON y lo publica | Clase, distancia, hora | Mensaje en `navai/2b/deteccion` | Ahmed | H5 (D13). En el H4 lo sustituye el simulador |
| 5 | Broker | Mosquitto 2.x, en el portátil | Recibe los mensajes y los reparte a quien esté suscrito | Mensajes MQTT | Los mismos mensajes a cada suscriptor | Alexandro | Funciona (D6) |
| 6 | Panel | Node-RED 5 + FlowFuse Dashboard 2 | Muestra cada aviso con clase, distancia, hora y retraso de llegada | Mensajes de `navai/2b/#` | Página web con la tabla de avisos | Alexandro | Funciona con mensajes simulados (D11) |
| 7 | Robot móvil | Omron LD-90 (AMR) · ARCL | Se para y se reanuda por orden (Nivel 2) | Órdenes ARCL por TCP | Movimiento del robot | Alexandro | Bloqueado: faltan la IP y el puerto ARCL (D8) |

### 2.3 Comunicaciones

| Enlace | De → a | Medio | Protocolo y puerto | Qué viaja |
| --- | --- | --- | --- | --- |
| A | Cámara → portátil | Cable USB 3 (puerto azul) | Librería RealSense (pyrealsense2) | Color 640 × 480 BGR y profundidad 640 × 480 a 30 img/s |
| B | Programa Python → Mosquitto | Red local (o el propio portátil) | MQTT 3.1.1 sobre TCP · 1883 | JSON de detección · QoS 1 |
| C | Mosquitto → Node-RED | Red local (o el propio portátil) | MQTT 3.1.1 sobre TCP · 1883 | Los mismos JSON · QoS 1 |
| D | Node-RED → navegador | Red local | HTTP · 1880 | El panel web |
| E | Node-RED → LD-90 (Nivel 2) | Wi-Fi del robot | ARCL sobre TCP · puerto pendiente | Órdenes de texto «parar» / «reanudar» |

Los temas, el formato del JSON y la justificación del QoS están en el D10 (`doc/NavAI_2B_temas_mqtt_v1.md`).

### 2.4 Qué pasa en una detección, paso a paso
1. La cámara entrega una pareja de imágenes (color y profundidad) alineadas: el mismo píxel es el mismo punto en las dos.
2. YOLO busca en la imagen en color y devuelve, por ejemplo, «persona» con una caja alrededor.
3. El programa toma la zona central de esa caja en la imagen de profundidad y calcula la mediana: así se descartan los bordes y los píxeles sin dato.
4. Con la clase, la distancia y la hora se monta un JSON y se publica en `navai/2b/deteccion`.
5. Mosquitto lo reparte. Node-RED lo recibe, calcula cuánto ha tardado en llegar y lo añade a la tabla del panel.
6. (Nivel 2) Si es una persona a menos de 1,5 m, Node-RED envía «parar» por ARCL. Cuando se despeja, «reanudar».

### 2.5 Niveles

| Nivel | Qué incluye | Bloques |
| --- | --- | --- |
| 1 · Base (objetivo de la pareja) | YOLO ya entrenado (persona y mochila), distancia, cámara en un carro, avisos por MQTT al panel, 20 escenas medidas | 1 a 6 |
| 2 · Objetivo | Modelo propio con al menos 2 clases nuevas, reglas por clase y distancia, montado en el LD-90, parada y reanudación por ARCL, caras pixeladas | 1 a 7 + entrenamiento fuera de línea |

### 2.6 Seguridad y privacidad dentro de la arquitectura
- La visión no es una función de seguridad: si NavAI falla, el LD-90 sigue protegido por su láser de seguridad, que no se toca.
- Ningún bloque guarda vídeo. Las fotos para entrenar solo se hacen con autorización y con las caras pixeladas (D9).
- Por MQTT solo viajan datos (clase, distancia, hora), nunca imágenes con caras.
- El broker no tiene contraseña porque solo se usa dentro de la red del aula; si el sistema saliera de ella, habría que activar usuario, contraseña y TLS.

## 3. Tabla de variables
*Parte de Ahmed: pendiente de su revisión.*

### 3.1 Variables del mensaje MQTT (las que salen del portátil)

| Variable | Qué es | Tipo | Unidad y rango | Ejemplo | Dónde se crea | Dónde se usa |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | Número de la detección | entero | 1, 2, 3… | 17 | Python (contador) | Panel: detectar repetidos o perdidos |
| `clase` | Qué se ha detectado | texto | `persona`, `mochila` (Nivel 2: + clases propias) | `"persona"` | YOLO | Panel; reglas del Nivel 2 |
| `distancia_m` | Distancia de la cámara al objeto | decimal | metros, 2 decimales · útil de 0,5 a 3 m | 1.85 | Cálculo de distancia (D7) | Panel; regla de parada (< 1,5 m) |
| `confianza` | Seguridad de YOLO en la clase | decimal | 0 a 1 | 0.91 | YOLO | Panel; filtro de falsas alarmas |
| `hora` | Momento de la detección | texto ISO 8601 | fecha y hora con milésimas y zona horaria | `"2026-12-22T10:15:03.250+01:00"` | Reloj del portátil | Panel: medir el retraso (R5 < 2 s) |
| `origen` | De dónde sale el aviso | texto | `simulado` o `camara` | `"camara"` | Python o simulador | Distinguir pruebas de datos reales |

### 3.2 Variables internas del programa de Python

| Variable | Qué es | Tipo | Unidad y valor | Dónde está |
| --- | --- | --- | --- | --- |
| `ANCHO`, `ALTO` | Resolución de las dos imágenes | entero | 640 × 480 píxeles | D4 / D7 |
| `FPS` | Imágenes por segundo que pide la cámara | entero | 30 img/s | D4 / D7 |
| `escala` | Paso de unidades del sensor a metros | decimal | 0,001 m por unidad (D435) | D4 / D7 |
| `prof_m` | Mapa de profundidad ya en metros | matriz 640 × 480 | metros · 0 = sin dato | D4 / D7 |
| caja `x1, y1, x2, y2` | Esquinas de la caja de YOLO | entero | píxeles | D5 / D7 |
| zona central | Parte de la caja usada para la distancia | matriz | píxeles | D7 |
| filtro | Fotogramas que se promedian para estabilizar la distancia | entero | 10 fotogramas | D7 |
| `fps` medido | Velocidad real del programa | decimal | img/s · requisito R3 ≥ 5 | D4 |

### 3.3 Variables del panel (Node-RED)

| Variable | Qué es | Unidad | Dónde está |
| --- | --- | --- | --- |
| Retraso | Hora de llegada al panel menos `hora` del mensaje | milisegundos · requisito R5 < 2000 ms | Nodo «Medir retraso y preparar tabla» |
| `filas` | Últimas 20 detecciones mostradas | — | Contexto del flujo |
| `vistos` | `id` ya recibidos, para descartar repetidos por QoS 1 | — | Contexto del flujo |
| Estado del sistema | Último valor de `navai/2b/estado` (retenido) | `en_marcha` / `parado` | Panel, grupo «Resumen» |

## 4. Resultados medidos hasta ahora

| Prueba | Resultado | Requisito | Evidencia |
| --- | --- | --- | --- |
| D11 · 10 mensajes simulados al panel | 10 de 10 mostrados con clase, distancia y hora; retraso de 1 a 7 ms | R5: < 2 s | `NavAI_2B_d11_panel_v1.jpg` y vídeo del H4 |
| D6 · mensaje de prueba en Mosquitto | Publicado y recibido en MQTT Explorer | — | `pruebas/NavAI_2B_d6_*.png` |
| D7 · error de distancia | Pendiente del ensayo con cinta métrica | R2: ≤ 10 cm de 0,5 a 3 m | — |

## 5. Limitaciones y pendientes de esta versión
- La cámara es la **D435**, no la D435i que cita la guía. No afecta a NavAI porque no se usa el sensor de movimiento (IMU).
- **ARCL (bloque 7):** el profesor no tiene todavía la IP ni el puerto del LD-90. El D8 está bloqueado; la nueva fecha es el 19/01/2027.
- El portátil no tiene GPU NVIDIA: YOLO va en la CPU. Hay que comprobar que llega a 5 img/s (R3) con el modelo elegido.
- El broker funciona sin contraseña, solo dentro de la red del aula.

## 6. Registro de cambios

| Versión | Fecha | Qué cambia y por qué |
| --- | --- | --- |
| v1 | 18/12/2026 | Primera versión para el hito H4 y la puerta P1: arquitectura, comunicaciones y tabla de variables |
