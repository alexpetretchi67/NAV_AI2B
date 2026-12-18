# NavAI · Protocolo de captura de imágenes y privacidad (D9)

| Dato | Valor |
| --- | --- |
| Proyecto | NavAI · Visión 3D para un robot móvil que vigila el pasillo |
| Grupo | 2.º CFGS Automatización y Robótica Industrial · 2B · IES Antonio Machado |
| Responsable | Ahmed Kadoussi |
| Documento | D9 · NavAI_2B_privacidad_v1 |
| Versión y fecha | v1 · 18/12/2026 |
| Hito | H4 (22/12/2026) |
| Documentos relacionados | D3 análisis de riesgos (riesgo R9 y apartado 3) · D12 documentación técnica |

## 1. Para qué sirve
NavAI usa una cámara que ve el pasillo, y en el pasillo hay personas. Este protocolo dice **cómo se hacen las fotos sin invadir la intimidad de nadie**: quién puede salir, qué se guarda, dónde, cuánto tiempo y quién lo ve. Se aplica a todas las imágenes del proyecto: pruebas, fotos para entrenar el modelo propio (Nivel 2) y vídeos de los hitos.

Las imágenes de personas son datos personales. Su tratamiento está sujeto al Reglamento General de Protección de Datos (RGPD) y a la Ley Orgánica 3/2018 (LOPDGDD). Ante cualquier duda, se pregunta al profesor **antes** de grabar.

## 2. Principios
1. **Sin permiso, no hay foto.** Solo salen personas que han firmado la autorización (anexo A).
2. **Lo mínimo.** Solo se hacen las fotos necesarias para probar y entrenar. Nunca se guarda vídeo de personas.
3. **Sin caras.** Las caras se pixelan antes de guardar o enviar cualquier imagen.
4. **Nadie se identifica.** NavAI detecta "una persona", nunca "quién es". No se usa reconocimiento facial.
5. **Nada público.** Las imágenes no salen del portátil del proyecto y nunca se suben a GitHub, que es público.
6. **Con fecha de borrado.** Todo se borra al terminar el proyecto y se anota en la bitácora.

## 3. Las reglas, pregunta a pregunta

| Pregunta | Regla |
| --- | --- |
| **Quién puede salir** | Solo voluntarios con la autorización escrita del anexo A. Si es menor de edad, firma su madre, padre o tutor legal. Sin autorización se usa un maniquí, una mochila sola o un objeto |
| **Quién no sale** | Nadie que no haya firmado, aunque pase por el pasillo. Si alguien entra en el plano sin autorización, se para y se borra la toma |
| **Qué se guarda** | Solo fotos fijas para etiquetar y probar, con las caras pixeladas. Los datos de las detecciones (clase, distancia y hora) no identifican a nadie y sí se pueden guardar |
| **Qué no se guarda** | Vídeo de personas. Fotos sin pixelar. Nombres o datos personales junto a una imagen |
| **Dónde se guarda** | En una carpeta local del portátil del proyecto (`NavAI_imagenes_privadas/`), fuera de la carpeta del repositorio |
| **Dónde no se guarda** | En GitHub, en la nube, en móviles personales o en redes sociales |
| **Quién lo ve** | Solo Ahmed, Alexandro y el profesor |
| **Cuánto tiempo** | Hasta la evaluación final del 10/06/2027. Ese día se borran y se anota en la bitácora |
| **Vídeos de los hitos** | Sin caras reconocibles. Si sale una persona, el profesor comprueba antes que tiene autorización de imagen |
| **Si alguien retira el permiso** | Se borran sus fotos en un máximo de 7 días y se anota en la bitácora. No hace falta que dé motivos |

## 4. Procedimiento de captura, paso a paso

**Antes**
1. Avisar al profesor de la sesión de fotos y elegir una hora de poco paso.
2. Comprobar que cada persona que va a salir tiene la autorización firmada. Las autorizaciones se guardan en papel y las custodia el profesor.
3. Explicar a los voluntarios para qué son las fotos y que pueden retirarse en cualquier momento.
4. Si no hay voluntarios suficientes, usar maniquí, mochilas u objetos.

**Durante**

5. Hacer solo fotos fijas, sin grabar vídeo.
6. Encuadrar la escena (objeto, distancia, luz), no a las personas.
7. Si alguien sin autorización entra en el plano, parar y borrar esa toma.

**Después**

8. Pixelar las caras **antes** de guardar las fotos en la carpeta privada (script de pixelado del Nivel 2, o a mano con un editor si aún no está hecho).
9. Comprobar una a una que no queda ninguna cara reconocible.
10. Anotar en la bitácora: fecha, cuántas fotos, con quién (sin nombres, por ejemplo "3 voluntarios con autorización") y dónde se han guardado.

**Al terminar el proyecto (10/06/2027)**

11. Borrar la carpeta `NavAI_imagenes_privadas/` del portátil y vaciar la papelera.
12. Anotar el borrado en la bitácora.

## 5. Qué va al repositorio y qué no

| Sí va a GitHub | No va a GitHub nunca |
| --- | --- |
| Código, documentos, tablas de resultados | Fotos o vídeos con personas |
| Capturas de pantalla del panel (solo datos) | Las autorizaciones firmadas |
| Fotos de objetos, mochilas solas o maniquí | El dataset de entrenamiento con personas |
| Métricas del modelo (números) | Cualquier archivo con nombres de voluntarios |

Para evitar subidas por error, el archivo `.gitignore` del repositorio excluye la carpeta `NavAI_imagenes_privadas/`.

## 6. Cómo se comprueba que se cumple (requisito R7)

| Comprobación | Quién | Cuándo | Meta |
| --- | --- | --- | --- |
| Hay una autorización por cada persona fotografiada | Ahmed | Cada sesión de fotos | 0 fotos sin autorización |
| No hay vídeos de personas en el portátil | Alexandro | Cada hito | 0 vídeos guardados |
| No hay caras sin pixelar en la carpeta privada | Ahmed | Cada sesión de fotos | 0 caras reconocibles |
| No hay imágenes de personas en GitHub | Alexandro | Antes de entregar cada hito | 0 imágenes |

---

## Anexo A · Modelo de autorización

**AUTORIZACIÓN PARA LA TOMA DE FOTOGRAFÍAS · Proyecto NavAI**
IES Antonio Machado · 2.º CFGS Automatización y Robótica Industrial · Curso 2026-2027

Yo, ____________________________________________ (nombre y apellidos),
☐ mayor de edad,  ☐ madre / padre / tutor legal de __________________________________,

**AUTORIZO** a los alumnos Ahmed Kadoussi y Alexandro Petretchi Atodiresei, bajo la supervisión del profesor del proyecto, a tomar fotografías fijas en las que yo (o la persona a mi cargo) aparezca, con estas condiciones:

1. **Para qué:** solo para probar y entrenar un sistema de visión artificial que detecta personas y objetos en el pasillo, dentro del proyecto de fin de ciclo.
2. **Sin identificación:** el sistema no identifica a nadie. Las caras se pixelan antes de guardar las fotos.
3. **Sin vídeo:** no se graba vídeo de personas.
4. **Dónde y quién:** las fotos se guardan solo en el portátil del proyecto. Solo las ven los dos alumnos y el profesor. No se publican en internet ni en redes sociales.
5. **Cuánto tiempo:** se borran como muy tarde el 10 de junio de 2027.
6. **Puedo retirar este permiso** en cualquier momento, sin dar motivos, avisando a los alumnos o al profesor. Mis fotos se borrarán en un máximo de 7 días.

Responsable del tratamiento: IES Antonio Machado. Puedo ejercer mis derechos de acceso, rectificación, supresión, oposición y limitación ante el centro.

Lugar y fecha: ______________________, ____ de ______________ de 20___

Firma: ___________________________

---

## Registro de cambios

| Versión | Fecha | Qué cambia y por qué |
| --- | --- | --- |
| v1 | 18/12/2026 | Primera versión para el hito H4. Amplía el apartado 3 del D3 y añade el modelo de autorización |
