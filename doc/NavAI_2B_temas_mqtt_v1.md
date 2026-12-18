# NavAI · Temas y mensajes MQTT (D10)

| Dato | Valor |
| --- | --- |
| Proyecto | NavAI · Visión 3D para un robot móvil que vigila el pasillo |
| Grupo | 2.º CFGS ARI · 2B · IES Antonio Machado |
| Autor | Alexandro Petretchi Atodiresei |
| Documento | D10 · NavAI_2B_temas_mqtt_v1 |
| Versión y fecha | v1 · 18/12/2026 |
| Hito | H4 (22/12/2026) |

## 1. Para qué sirve este documento
Define cómo viajan los avisos de NavAI desde el portátil hasta el panel. Así los dos programas (el de Python que detecta y el panel de Node-RED que muestra) "hablan el mismo idioma".

**Cómo funciona MQTT, en corto:** hay un servidor central, el **broker** (Mosquitto). Un programa **publica** un mensaje en un **tema** (una dirección, como `navai/2b/deteccion`) y el broker se lo entrega a todos los programas **suscritos** a ese tema. El que envía y el que recibe no se conocen entre sí: los dos solo hablan con el broker.

## 2. Datos de conexión

| Dato | Valor |
| --- | --- |
| Broker | Mosquitto 2.x, en el portátil del proyecto |
| Dirección | `localhost` desde el propio portátil; su IP de la red del aula desde otro equipo |
| Puerto | 1883 (TCP, MQTT sin cifrar, solo dentro de la red del aula) |
| Versión del protocolo | MQTT 3.1.1 |
| Herramienta de depuración | MQTT Explorer, suscrito a `navai/#` |

## 3. Tabla de temas

Todos los temas empiezan por `navai/2b/` para no mezclarse con los de la otra pareja (2A) si se usa el mismo broker. El panel se suscribe a `navai/2b/#` (el `#` significa "todo lo que haya debajo").

| Tema | Quién publica | Quién lo recibe | Contenido | QoS | Retenido | Nivel |
| --- | --- | --- | --- | --- | --- | --- |
| `navai/2b/deteccion` | Script de Python (D13). En el H4, el simulador | Panel de Node-RED | Un JSON por cada objeto detectado: clase, distancia y hora | 1 | No | 1 · Base |
| `navai/2b/estado` | Script de Python | Panel de Node-RED | `"en_marcha"` al arrancar y `"parado"` al cerrar o si se cae (último deseo, *last will*) | 1 | Sí | 1 · Base |
| `navai/2b/arcl/orden` | Node-RED (reglas) | Puente ARCL hacia el LD-90 | `"parar"` o `"reanudar"` | 1 | No | 2 · Objetivo (pendiente de los datos ARCL) |

## 4. Mensaje de detección (JSON)

### Ejemplo
```json
{
  "id": 17,
  "clase": "persona",
  "distancia_m": 1.85,
  "confianza": 0.91,
  "hora": "2026-12-22T10:15:03.250+01:00",
  "origen": "simulado"
}
```

### Campos

| Campo | Tipo | Unidad | Ejemplo | Qué significa |
| --- | --- | --- | --- | --- |
| `id` | número entero | — | 17 | Número de la detección. Sube de 1 en 1 desde que arranca el programa. Sirve para detectar mensajes repetidos o perdidos |
| `clase` | texto | — | `"persona"` | Qué ha detectado YOLO: `"persona"` o `"mochila"` (Nivel 1). En el Nivel 2 se añaden las clases propias |
| `distancia_m` | número decimal | metros (m) | 1.85 | Distancia de la cámara al objeto, con 2 decimales (resolución de 1 cm). Rango útil: 0,5 a 3 m |
| `confianza` | número decimal | 0 a 1 | 0.91 | Seguridad de YOLO en la clase (0,91 = 91 %) |
| `hora` | texto | ISO 8601 | `"2026-12-22T10:15:03.250+01:00"` | Fecha y hora en que se detectó, con milésimas y zona horaria. El panel la compara con la hora de llegada para medir el retraso (R5: < 2 s) |
| `origen` | texto | — | `"simulado"` | `"simulado"` en las pruebas del H4 y `"camara"` cuando venga de la RealSense (H5) |

**Reglas del mensaje**
- Texto en UTF-8, nombres de campo en minúsculas y sin tildes.
- Unidades del SI: la distancia siempre en metros, nunca en centímetros.
- Nunca se envía una imagen con caras reconocibles por MQTT (protocolo de privacidad, D9).

## 5. Por qué QoS 1

El QoS es el nivel de garantía de entrega que pide el que publica:

| QoS | Qué garantiza | ¿Lo usamos? |
| --- | --- | --- |
| 0 | Se envía una vez y no se comprueba. Si se pierde, se pierde | No: con la wifi del aula y el carro en movimiento se puede perder un aviso, y el requisito R4 pide 20 de 20 |
| **1** | **Llega al menos una vez: se repite hasta que el broker confirma** | **Sí** |
| 2 | Llega exactamente una vez (4 mensajes de ida y vuelta) | No: es más lento y no hace falta |

**Justificación:** un aviso de persona o mochila no se puede perder (R4: 20 de 20 detecciones en el broker), así que el QoS 0 no vale. El QoS 1 lo garantiza. Su único inconveniente es que, a veces, un mensaje puede llegar repetido; eso no es un problema porque cada mensaje lleva su `id` y el panel puede ignorar un `id` que ya ha recibido. El QoS 2 evitaría el repetido, pero añade retraso, y el panel tiene que mostrar el aviso en menos de 2 s (R5).

**Por qué `estado` es retenido:** el broker guarda el último mensaje de ese tema. Así, si el panel se abre después de arrancar el script, sabe enseguida si el sistema está en marcha sin esperar a la siguiente detección. Las detecciones no son retenidas, para que no aparezca un aviso viejo al abrir el panel.

## 6. Cómo se comprueba
1. Arrancar Mosquitto y abrir MQTT Explorer conectado a `localhost:1883`.
2. Publicar el JSON de ejemplo en `navai/2b/deteccion` con QoS 1.
3. Comprobar en MQTT Explorer que aparece en el tema correcto y con todos los campos.
4. Esa misma prueba con 10 mensajes es el criterio del D11 (panel con mensajes simulados).

## 7. Registro de cambios

| Versión | Fecha | Qué cambia y por qué |
| --- | --- | --- |
| v1 | 18/12/2026 | Primera versión para el hito H4 |
