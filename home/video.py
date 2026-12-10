"""Recorrido de cámara alrededor de la granja, con el trigo al viento.

Uso, desde esta carpeta (necesita home.blend, que genera home.py):
    blender -b home.blend --python video.py                  (video completo)
    blender -b home.blend --python video.py -- prueba        (6 cuadros a media resolución)

Guarda además recorrido.blend, con la animación, para abrirlo en Blender.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
FPS, SEGUNDOS = 24, 16
CUADROS = FPS * SEGUNDOS
CENTRO = Vector((-0.8, 4.5, 0))
# (ángulo en grados, distancia, altura de la cámara, altura a la que mira, x, y a la que mira)
RUTA = [
    (-109, 33.0, 2.7, 4.1, 0.6, 3.0),     # portada
    (-142, 30.0, 3.8, 3.6, -1.5, 3.5),
    (-182, 28.0, 5.0, 3.2, -2.0, 4.5),    # chimenea
    (-228, 30.0, 7.2, 3.0, -1.0, 5.0),
    (-272, 32.0, 8.6, 3.0, -0.5, 5.0),    # parte trasera
    (-320, 31.0, 8.0, 3.2, 0.5, 4.5),
    (-362, 31.0, 6.4, 3.6, 1.5, 4.0),     # árbol
    (-416, 32.0, 3.6, 3.9, 1.5, 3.0),
]
VIENTO = 0.11                      # metros que se desplaza la punta del trigo
RACHAS = 7                         # vaivenes completos en todo el video (entero: bucle limpio)

scene = bpy.context.scene


def interpolar(t):
    """Curva suave y cerrada por los puntos de RUTA. t va de 0 a 1."""
    vuelta = 360.0
    tiempos = [(RUTA[0][0] - p[0]) / vuelta for p in RUTA]
    n = len(RUTA)

    def punto(i):
        k, r = divmod(i, n)
        p = RUTA[r]
        return tiempos[r] + k, [p[0] - k * vuelta, *p[1:]]

    i = max(j for j in range(n) if tiempos[j] <= t)
    (t0, p0), (t1, p1), (t2, p2), (t3, p3) = (punto(i + d) for d in (-1, 0, 1, 2))
    h, s = t2 - t1, (t - t1) / (t2 - t1)
    res = []
    for a, b, c, d in zip(p0, p1, p2, p3):
        m1, m2 = (c - a) / (t2 - t0) * h, (d - b) / (t3 - t1) * h
        res.append((2 * s**3 - 3 * s**2 + 1) * b + (s**3 - 2 * s**2 + s) * m1 +
                   (-2 * s**3 + 3 * s**2) * c + (s**3 - s**2) * m2)
    return res


def animar_camara():
    cam = bpy.data.objects.new("cam_recorrido", bpy.data.cameras.new("cam_recorrido"))
    cam.data.lens, cam.data.clip_end = 38, 1000
    mira = bpy.data.objects.new("mira_recorrido", None)
    for o in (cam, mira):
        scene.collection.objects.link(o)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = mira, "TRACK_NEGATIVE_Z", "UP_Y"
    for f in range(1, CUADROS + 1):
        ang, dist, alto, mz, mx, my = interpolar((f - 1) / CUADROS)
        a = math.radians(ang)
        cam.location = (CENTRO.x + dist * math.cos(a), CENTRO.y + dist * math.sin(a), alto)
        mira.location = (mx, my, mz)
        cam.keyframe_insert("location", frame=f)
        mira.keyframe_insert("location", frame=f)
    scene.camera = cam


def viento():
    """Convierte las copias de trigo en instancias de unas pocas fuentes que se mecen.

    Instanciar colecciones evita que Blender calcule la geometría de miles de copias.
    """
    fuentes = {}
    sembrados = [o for o in scene.objects
                 if o.type == "MESH" and o.data.name.startswith(("trigo_", "mata_"))]
    for o in sembrados:
        malla = o.data
        if malla.name not in fuentes:
            col = bpy.data.collections.new(f"fuente_{malla.name}")
            origen = bpy.data.objects.new(f"fuente_{malla.name}", malla)
            col.objects.link(origen)
            ondular(origen, len(fuentes) * 1.3)
            fuentes[malla.name] = col
        copia = bpy.data.objects.new(o.name + "_i", None)
        copia.instance_type, copia.instance_collection = "COLLECTION", fuentes[malla.name]
        copia.location, copia.rotation_euler = o.location.copy(), o.rotation_euler.copy()
        copia.scale = o.scale.copy()
        copia.empty_display_size = 0.1
        for c in o.users_collection:
            c.objects.link(copia)
    for o in sembrados:
        bpy.data.objects.remove(o)
    print("INSTANCIAS", len(sembrados), "FUENTES", len(fuentes))


def ondular(objeto, fase):
    """Dos formas (seno y coseno según la posición) cuya mezcla da una ola que avanza."""
    base = objeto.shape_key_add(name="base", from_mix=False)
    onda = 2 * math.pi / 2.0          # longitud de onda = lado de un parche
    formas = []
    for nombre, funcion in (("ola_cos", math.cos), ("ola_sen", math.sin)):
        k = objeto.shape_key_add(name=nombre, from_mix=False)
        k.slider_min, k.slider_max = -1.5, 1.5
        for v, punto in zip(base.data, k.data):
            peso = (max(0.0, v.co.z) / 0.7) ** 2
            punto.co = v.co + Vector((VIENTO * peso * funcion(onda * (v.co.x + 0.5 * v.co.y)), 0, 0))
        formas.append(k)
    for f in range(1, CUADROS + 1):
        w = 2 * math.pi * RACHAS * (f - 1) / CUADROS + fase * 0.35
        racha = 1.0 + 0.35 * math.sin(2 * math.pi * 2 * (f - 1) / CUADROS + fase)
        for k, valor in zip(formas, (math.cos(w), math.sin(w))):
            k.value = valor * racha
            k.keyframe_insert("value", frame=f)


prueba = "prueba" in sys.argv
scene.frame_start, scene.frame_end, scene.render.fps = 1, CUADROS, FPS
animar_camara()
viento()

# luz de relleno para la cara de atrás, que el sol de atardecer no alcanza
relleno = bpy.data.objects.new("sol_relleno", bpy.data.lights.new("sol_relleno", "SUN"))
relleno.data.energy, relleno.data.color = 1.6, (0.80, 0.74, 0.90)
relleno.data.angle = math.radians(12)
relleno.rotation_euler = (math.radians(62), 0, math.radians(148))
scene.collection.objects.link(relleno)

sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import materiales  # noqa: E402

materiales.usar_cycles(scene, muestras=64)
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080

if prueba:
    scene.render.resolution_percentage = 50
    for f in range(1, CUADROS, CUADROS // 6):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(AQUI, "render", "prueba_video", f"c{f:03d}.png")
        bpy.ops.render.render(write_still=True)
else:
    ajustes = scene.render.image_settings
    ajustes.media_type = "VIDEO"
    ajustes.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = "//render/recorrido.mp4"
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "recorrido.blend"), copy=True)
    scene.render.filepath = os.path.join(AQUI, "render", "recorrido.mp4")
    bpy.ops.render.render(animation=True)
