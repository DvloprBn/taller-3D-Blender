# Taller 3D — estado

## ESTADO VIVO (2026-12-09)

Proyecto `home/` (la granja) **en pausa por decisión del dueño**. Pendientes: solo en `PENDIENTES.md`.

| Parte | Estado |
|---|---|
| Exterior, fases 1 a 5 (volumen, huecos, relieve, materiales, entorno y luz) | Construido; sin comentarios del dueño sobre la fase 5 |
| Video exterior (`render/recorrido.mp4`, 16 s, 1080p) | Terminado; sin revisar por el dueño |
| Sala, fases 1 a 4 (cuarto, muebles, detalles, luz de tarde apagada) | Construida; fase 4 sin revisar |
| Video de la sala (`render/recorrido_sala.mp4`, 20 s, 720p) | Renderizando al documentar (cuadro 200 de 480 a las 20:15; fin estimado 20:50). **Verificar que terminó** |
| Comedor y entrada, fase 1 (cuartos y paso) | Construida; solo vistas previas en `render/prueba_comedor/`, sin renders finales |
| Comedor y entrada, fases 2 a 4 | Sin empezar |

## Cómo regenerar (desde `home/`)

`B=/opt/blender-5.3.0-linux-x64/blender` (Blender 5.3). El orden importa.

| Comando | Produce |
|---|---|
| `$B -b --factory-startup --python home.py` | `home.blend` y renders del exterior (`-- portada` para una sola vista) |
| `$B -b home.blend --python video.py` | `recorrido.blend` y el video exterior (`-- prueba` para cuadros sueltos) |
| `$B -b home.blend --python interiores.py` | `sala.blend` y renders de la sala (incluye acabados de la entrada) |
| `$B -b sala.blend --python video_sala.py` | `recorrido_sala.blend` y el video de la sala |
| `$B -b sala.blend --python comedor.py` | `comedor.blend` y renders del comedor (`-- prueba` usa el procesador) |

No se probó regenerar desde un clon limpio.

## Archivos

| Archivo | Qué hace |
|---|---|
| `home.py` | Medidas, muros, huecos, techos, cámaras y orden de las fases |
| `detalles.py` | Relieve: tablas, tejas, ladrillo, carpintería, porche, galería. Clases `Lote` y `Muro` |
| `materiales.py` | Materiales procedurales y activación de Cycles en la GPU |
| `entorno.py` | Trigo, patio, camino, árbol, cerca, pinos, montañas, cielo y sol |
| `interiores.py` | Sala (4 fases) y acabados de la entrada |
| `comedor.py` | Comedor y paso desde la entrada |
| `video.py`, `video_sala.py` | Recorridos de cámara |

## Decisiones

- Referencia: la granja, casa de campo de madera. Dos imágenes de las guardadas son de otra casa y no se usan.
- Medidas estimadas a ojo; la parte trasera es interpretación propia. Chimenea ensanchada a 1.8 m.
- Sala «del ventilador» (opción A); libreros angostos (46 cm) para conservar las ventanas.
- Interiores con todo apagado, como en el juego. En la sala el sol entra por las ventanas traseras (solo en `sala.blend`).
- En los interiores se quitan los vidrios opacos para que entre la luz.
- Comedor: planta baja del volumen de dos pisos; escalera a la derecha sin planta alta; la cocina queda como puerta y se hará aparte.

## Lo aprendido

- Instanciar colecciones (no copiar objetos con formas animadas) mantiene ligero un campo de trigo al viento.
- Probar 6 u 8 cuadros antes de un video evita renders perdidos (aparecieron fondo vacío, cámara cerca y entrada sin acabados).
- Un MP4 está vacío hasta que el render termina.

## Historial

| Fecha | Qué |
|---|---|
| 2026-12-09 | Conexión con el MCP de Blender, prueba del gato (borrada), granja exterior completa y su video, sala completa y su video, fase 1 del comedor. Repositorio local |
