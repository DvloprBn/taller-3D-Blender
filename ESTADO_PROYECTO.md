# Taller 3D — estado

## ESTADO VIVO (2026-12-10)

- **Situación:** práctica `home/` (la granja) construida por completo; falta la revisión del dueño y el video final.
- **Hecho:** exterior, sala, comedor y entrada (4 fases), cocina, planta alta (pasillo y dos recámaras), granero y tractor. Escena completa en `home/casa.blend`.
- **Pruebas:** huecos del exterior comprobados por rayo (antes de amueblar) y revisión visual de renders; no hay pruebas automáticas, no se comprobaron choques entre muebles ni se probó regenerar desde un clon limpio.
- **Video final:** renderizando desde el 2026-12-10 como proceso independiente (1,440 cuadros, 60 s, 720p). Resultado: `home/render/granja.mp4`; registro: `home/render/video.log`. Si se cortó: `sh home/render/lanzar.sh` (o `home/video_casa.py` a mano, ver cabecera) retoma desde el último cuadro.
- **Siguiente:** revisar el video y la escena. El proyecto nuevo «The Dreaming» (`dvlopmnt/the-dreaming`) va en su propio chat y repo.

## Cómo regenerar (desde `home/`)

`B=/opt/blender-5.3.0-linux-x64/blender` (Blender 5.3). El orden importa.

| Comando | Produce |
|---|---|
| `$B -b --factory-startup --python home.py` | `home.blend` y renders del exterior (`-- portada` para una sola vista) |
| `$B -b home.blend --python video.py` | `recorrido.blend` y el video exterior (`-- prueba` para cuadros sueltos) |
| `$B -b home.blend --python interiores.py` | `sala.blend` y renders de la sala (incluye acabados de la entrada) |
| `$B -b sala.blend --python video_sala.py` | `recorrido_sala.blend` y el video de la sala |
| `$B -b sala.blend --python comedor.py` | `comedor.blend` y renders del comedor (`-- prueba` usa el procesador) |

No se probó regenerar desde un clon limpio. Tras `comedor.py` siguen, en este orden (con `-- prueba` para vistas rápidas):

| Comando | Produce |
|---|---|
| `$B -b comedor.blend --python objetos_comedor.py` | `comedor3.blend` (fases 3 y 4) |
| `$B -b comedor3.blend --python cocina.py` | `cocina.blend` |
| `$B -b cocina.blend --python planta_alta.py` | `alta.blend` |
| `$B -b alta.blend --python extras.py` | `casa.blend`: escena completa, con granero y tractor |
| `$B -b casa.blend --python video_casa.py` y luego `$B -b --factory-startup --python video_casa.py -- montar` | `render/granja.mp4` |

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
| `comun.py` | Ayudantes que comparten los cuatro scripts siguientes |
| `objetos_comedor.py`, `cocina.py`, `planta_alta.py`, `extras.py` | Objetos y luz del comedor, cocina, planta alta, granero y tractor |

## Decisiones

- Referencia: la granja, casa de campo de madera. Dos imágenes de las guardadas son de otra casa y no se usan.
- Medidas estimadas a ojo; la parte trasera es interpretación propia. Chimenea ensanchada a 1.8 m.
- Sala «del ventilador» (opción A); libreros angostos (46 cm) para conservar las ventanas.
- Interiores con todo apagado, como en el juego. En la sala el sol entra por las ventanas traseras (solo en `sala.blend`).
- En los interiores se quitan los vidrios opacos para que entre la luz.
- La ventana trasera del muro derecho del comedor se tapa por dentro porque la cruzaría la escalera (por fuera sigue igual).
- Comedor: planta baja del volumen de dos pisos; escalera a la derecha. La planta alta y la cocina se agregaron el 2026-12-10.

## Lo aprendido

- Instanciar colecciones (no copiar objetos con formas animadas) mantiene ligero un campo de trigo al viento.
- Probar 6 u 8 cuadros antes de un video evita renders perdidos (aparecieron fondo vacío, cámara cerca y entrada sin acabados).
- Un MP4 está vacío hasta que el render termina.
- Dos caras en el mismo plano se ven negras en Cycles: los forros se separan unos milímetros del muro.
- Un video largo se renderiza como cuadros sueltos (reanudable) y se une al final; antes se comprueban choques de la cámara con rayos.

## Historial

| Fecha | Qué |
|---|---|
| 2026-12-09 | Conexión con el MCP de Blender, prueba del gato (borrada), granja exterior completa y su video, sala completa, fase 1 del comedor; video de la sala lanzado. Repositorio local y cierre |
| 2026-12-10 | Distribución del comedor aprobada; franja negra del paso corregida (caras en el mismo plano); fase 2 construida y renderizada |
| 2026-12-10 | Fases 3 y 4 del comedor, cocina, planta alta, granero y tractor; renders finales |
