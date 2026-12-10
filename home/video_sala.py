"""Recorrido de cámara por dentro de la sala.

Uso, desde esta carpeta (necesita sala.blend, que genera interiores.py):
    blender -b sala.blend --python video_sala.py                (video completo)
    blender -b sala.blend --python video_sala.py -- prueba      (8 cuadros a media resolución)

Guarda además recorrido_sala.blend para abrirlo en Blender.
"""
import math
import os
import sys
import time

import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import materiales  # noqa: E402

FPS, SEGUNDOS = 24, 20
CUADROS = FPS * SEGUNDOS
# (segundo, x, y, z, rumbo en grados, inclinación, lente). Rumbo 180 = hacia la chimenea;
# 270 = hacia el porche; 360 = hacia el paso; 450 = hacia el muro del cuadro.
RUTA = [
    (0.0, -3.50, 5.20, 2.05, 180, -5, 20),
    (3.0, -4.80, 5.20, 1.90, 180, -5, 24),
    (5.5, -5.55, 5.55, 1.92, 233, -13, 24),    # globo y gimnasio
    (8.0, -5.90, 6.65, 2.10, 272, -16, 22),    # sofá
    (10.5, -6.90, 5.90, 2.02, 335, -11, 22),
    (13.0, -6.40, 4.25, 1.90, 400, -7, 22),
    (15.5, -5.35, 4.30, 1.85, 447, -2, 26),    # cuadro
    (17.8, -4.20, 4.75, 1.95, 500, -5, 22),
]

scene = bpy.context.scene


def interpolar(t):
    """Curva suave y cerrada por RUTA; el rumbo suma una vuelta completa en cada ciclo."""
    n = len(RUTA)

    def punto(i):
        k, r = divmod(i, n)
        p = list(RUTA[r])
        p[0] += k * SEGUNDOS
        p[4] += k * 360
        return p

    i = max(j for j in range(n) if RUTA[j][0] <= t)
    p0, p1, p2, p3 = (punto(i + d) for d in (-1, 0, 1, 2))
    h, s = p2[0] - p1[0], (t - p1[0]) / (p2[0] - p1[0])
    res = []
    for a, b, c, d in zip(p0[1:], p1[1:], p2[1:], p3[1:]):
        m1, m2 = (c - a) / (p2[0] - p0[0]) * h, (d - b) / (p3[0] - p1[0]) * h
        res.append((2 * s**3 - 3 * s**2 + 1) * b + (s**3 - 2 * s**2 + s) * m1 +
                   (-2 * s**3 + 3 * s**2) * c + (s**3 - s**2) * m2)
    return res


cam = bpy.data.objects.new("cam_recorrido_sala", bpy.data.cameras.new("cam_recorrido_sala"))
cam.data.clip_start, cam.data.clip_end = 0.05, 1000
scene.collection.objects.link(cam)
for f in range(1, CUADROS + 1):
    x, y, z, rumbo, incl, lente = interpolar((f - 1) / FPS)
    cam.location = (x, y, z)
    cam.rotation_euler = (math.radians(90 + incl), 0, math.radians(rumbo - 90))
    cam.data.lens = lente
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
scene.camera = cam
scene.frame_start, scene.frame_end, scene.render.fps = 1, CUADROS, FPS

materiales.usar_cycles(scene, muestras=160)
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.view_settings.exposure = 0.95

if "prueba" in sys.argv:
    scene.render.resolution_percentage = 100
    for f in range(1, CUADROS, CUADROS // 8):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(AQUI, "render", "prueba_sala", f"c{f:03d}.png")
        inicio = time.time()
        bpy.ops.render.render(write_still=True)
        print("SEGUNDOS", f, round(time.time() - inicio, 1))
else:
    ajustes = scene.render.image_settings
    ajustes.media_type = "VIDEO"
    ajustes.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = "//render/recorrido_sala.mp4"
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "recorrido_sala.blend"), copy=True)
    scene.render.filepath = os.path.join(AQUI, "render", "recorrido_sala.mp4")
    bpy.ops.render.render(animation=True)
