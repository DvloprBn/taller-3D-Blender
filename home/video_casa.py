"""Video final: un minuto por la granja (llegada, planta baja, escalera, planta alta y vista aérea).

    blender -b casa.blend --python video_casa.py -- revisar    (choques de la cámara y 30 cuadros chicos)
    blender -b casa.blend --python video_casa.py               (cuadros en render/cuadros/; reanudable)
    blender -b --factory-startup --python video_casa.py -- montar   (une los cuadros en render/granja.mp4)
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True

FPS, SEGUNDOS = 24, 60
CUADROS = FPS * SEGUNDOS
CARPETA = os.path.join(AQUI, "render", "cuadros")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

if "montar" in ARGS:
    scene = bpy.context.scene
    editor = scene.sequence_editor_create()
    nombres = [f"c{f:04d}.png" for f in range(1, CUADROS + 1)]
    faltan = [n for n in nombres if not os.path.exists(os.path.join(CARPETA, n))]
    assert not faltan, f"faltan {len(faltan)} cuadros"
    tira = editor.strips.new_image("cuadros", os.path.join(CARPETA, nombres[0]), 1, 1)
    for n in nombres[1:]:
        tira.elements.append(n)
    scene.frame_start, scene.frame_end, scene.render.fps = 1, CUADROS, FPS
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "Standard"          # los cuadros ya traen su color
    ajustes = scene.render.image_settings
    ajustes.media_type = "VIDEO"
    ajustes.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = os.path.join(AQUI, "render", "granja.mp4")
    bpy.ops.render.render(animation=True)
    sys.exit(0)

import materiales  # noqa: E402

scene = bpy.context.scene


def camino(y):
    return -2.3 + 2.4 * math.sin((y + 0.6) / 9.0)


def peldano(y):
    """Altura de los ojos sobre la escalera."""
    return 0.615 + (min(max((y - 4.3) / 0.27 + 0.5, 0), 15)) * (2.885 / 15) + 1.55


# Tramos con corte entre ellos: (inicio, fin, exterior, [(segundo, posición, punto que mira, lente)])
TRAMOS = [
    (0, 12, True, [
        (0, (camino(-26), -26, 2.2), (-1.5, 2, 3.8), 32),
        (4, (camino(-17), -17, 2.0), (-1.8, 2, 3.2), 32),
        (8, (camino(-8), -8, 2.0), (-2.3, 2.2, 2.4), 32),
        (12, (-2.3, -1.4, 2.3), (-2.3, 2.3, 1.8), 30)]),
    (12, 40, False, [
        (12.0, (-2.35, 2.75, 2.15), (-2.0, 7.0, 1.8), 20),
        (14.0, (-2.2, 4.6, 2.15), (-5.5, 5.4, 1.7), 20),
        (16.0, (-3.9, 5.15, 2.12), (-8.3, 5.2, 1.6), 20),
        (18.0, (-4.9, 5.4, 2.1), (-8.0, 4.4, 1.5), 22),
        (20.0, (-5.2, 5.6, 2.1), (-6.0, 2.4, 1.3), 22),
        (22.0, (-4.5, 5.2, 2.12), (-2.0, 4.6, 1.6), 20),
        (24.5, (-2.0, 4.75, 2.17), (2.0, 4.4, 1.6), 20),
        (27.0, (0.5, 4.85, 2.17), (3.2, 2.9, 1.2), 20),
        (29.0, (1.9, 5.15, 2.17), (4.0, 3.0, 1.3), 21),
        (30.5, (2.35, 5.9, 2.17), (1.8, 8.6, 1.5), 20),
        (32.0, (2.55, 6.85, 2.15), (0.4, 7.8, 1.3), 19),
        (34.0, (2.65, 7.2, 2.15), (4.6, 8.6, 1.5), 19),
        (35.7, (2.35, 6.0, 2.17), (4.5, 4.2, 1.5), 20),
        (37.0, (3.9, 4.9, 2.17), (5.8, 4.6, 1.8), 20),
        (38.2, (5.3, 3.65, 2.2), (5.75, 7.0, 2.9), 20),
        (40.0, (5.75, 4.4, peldano(4.4)), (5.7, 8.5, 3.9), 20)]),
    (40, 52, False, [
        (40.0, (5.75, 5.0, peldano(5.0)), (5.7, 8.6, 4.4), 19),
        (42.5, (5.75, 7.6, peldano(7.6)), (4.6, 8.9, 4.6), 19),
        (43.8, (5.25, 8.45, 5.05), (4.4, 5.0, 4.4), 19),
        (45.2, (4.55, 6.9, 5.05), (3.6, 4.9, 4.4), 19),
        (46.6, (4.35, 5.45, 5.05), (1.0, 6.8, 4.1), 18),
        (47.8, (2.9, 5.35, 5.05), (1.35, 7.9, 3.9), 18),
        (48.8, (4.05, 5.42, 5.05), (3.0, 2.8, 4.2), 19),
        (49.6, (4.55, 4.8, 5.05), (4.5, 1.5, 4.3), 19),
        (50.8, (4.65, 2.75, 5.05), (3.2, 1.0, 4.2), 19),
        (52.0, (4.3, 1.8, 5.05), (1.4, 2.9, 4.1), 19)]),
    (52, 60, True, [
        (52, (-11.5, -27, 2.7), (0.6, 3, 4.1), 40),
        (56, (-18, -30, 9.0), (2.0, 4, 3.0), 38),
        (60, (-25, -33, 18), (3.0, 6, 1.5), 36)]),
]


def curva(claves, t):
    """Hermite suave por las claves [(t, pos, mira, lente)]."""
    ts = [c[0] for c in claves]
    vals = [(*c[1], *c[2], c[3]) for c in claves]
    n = len(ts)
    i = min(max(j for j in range(n) if ts[j] <= t), n - 2)

    def pendiente(k):
        a, b = max(k - 1, 0), min(k + 1, n - 1)
        return [(q - p) / (ts[b] - ts[a]) for p, q in zip(vals[a], vals[b])]

    h = ts[i + 1] - ts[i]
    s = (t - ts[i]) / h
    return [(2 * s**3 - 3 * s**2 + 1) * a + (s**3 - 2 * s**2 + s) * h * ma +
            (-2 * s**3 + 3 * s**2) * b + (s**3 - s**2) * h * mb
            for a, b, ma, mb in zip(vals[i], vals[i + 1], pendiente(i), pendiente(i + 1))]


def tramo_de(f):
    t = (f - 1) / FPS
    return next(tr for tr in TRAMOS if tr[0] <= t < tr[1])


def pose(f):
    t = (f - 1) / FPS
    x, y, z, mx, my, mz, lente = curva(tramo_de(f)[3], t)
    return Vector((x, y, z)), Vector((mx, my, mz)), lente


cam = bpy.data.objects.new("cam_final", bpy.data.cameras.new("cam_final"))
cam.data.clip_start, cam.data.clip_end = 0.05, 2000
scene.collection.objects.link(cam)
scene.camera = cam
previa = None
for f in range(1, CUADROS + 1):
    pos, mira, lente = pose(f)
    giro = (mira - pos).to_track_quat("-Z", "Y").to_euler("XYZ", previa) if previa else \
        (mira - pos).to_track_quat("-Z", "Y").to_euler()
    previa = giro
    cam.location, cam.rotation_euler, cam.data.lens = pos, giro, lente
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
scene.frame_start, scene.frame_end, scene.render.fps = 1, CUADROS, FPS


# ---------------------------------------------------------------- trigo al viento (instancias)
def ondular(objeto, fase):
    base = objeto.shape_key_add(name="base", from_mix=False)
    onda = 2 * math.pi / 2.0
    formas = []
    for nombre, funcion in (("ola_cos", math.cos), ("ola_sen", math.sin)):
        k = objeto.shape_key_add(name=nombre, from_mix=False)
        k.slider_min, k.slider_max = -1.5, 1.5
        for v, punto in zip(base.data, k.data):
            peso = (max(0.0, v.co.z) / 0.7) ** 2
            punto.co = v.co + Vector((0.11 * peso * funcion(onda * (v.co.x + 0.5 * v.co.y)), 0, 0))
        formas.append(k)
    for f in range(1, CUADROS + 1):
        w = 2 * math.pi * 26 * (f - 1) / CUADROS + fase * 0.35
        racha = 1.0 + 0.35 * math.sin(2 * math.pi * 7 * (f - 1) / CUADROS + fase)
        for k, valor in zip(formas, (math.cos(w), math.sin(w))):
            k.value = valor * racha
            k.keyframe_insert("value", frame=f)


fuentes = {}
sembrados = [o for o in scene.objects if o.type == "MESH" and o.data.name.startswith(("trigo_", "mata_"))]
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
    copia.location, copia.rotation_euler, copia.scale = o.location.copy(), o.rotation_euler.copy(), o.scale.copy()
    for c in o.users_collection:
        c.objects.link(copia)
for o in sembrados:
    bpy.data.objects.remove(o)

# ---------------------------------------------------------------- luz según el tramo
sol = bpy.data.objects["sol"]
interiores_ = [o for o in scene.objects if o.type == "LIGHT" and o.name.startswith("luz_")]


def ambiente(f):
    ini, fin, exterior, _ = tramo_de(f)
    if exterior:
        sol.rotation_euler = (math.radians(77), 0, math.radians(-48))
        sol.data.energy, sol.data.color, sol.data.angle = 5.2, (1.0, 0.62, 0.33), math.radians(1.2)
        expo = 0.0
    else:
        sol.rotation_euler = Vector((-0.42, -0.84, -0.34)).to_track_quat("-Z", "Y").to_euler()
        sol.data.energy, sol.data.color, sol.data.angle = 14.0, (1.0, 0.66, 0.36), math.radians(0.8)
        expo = 1.05
    for o in interiores_:
        o.hide_render = exterior
    t = (f - 1) / FPS
    bordes = [d for b, d in ((ini, t - ini), (fin, fin - t)) if b in (0, 12, 52, 60)]
    if bordes and min(bordes) < 0.4:                           # fundido en los cortes
        expo -= 7 * (1 - min(bordes) / 0.4) ** 2
    scene.view_settings.exposure = expo


materiales.usar_cycles(scene, muestras=128)
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"


def render(f, ruta):
    scene.frame_set(f)
    ambiente(f)
    scene.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


if "revisar" in ARGS:
    scene.frame_set(1)
    choques = []
    dg = bpy.context.evaluated_depsgraph_get()
    for f in range(1, CUADROS):
        if tramo_de(f) != tramo_de(f + 1):
            continue
        a, b = pose(f)[0], pose(f + 1)[0]
        d = b - a
        dio, _, _, _, obj, _ = scene.ray_cast(dg, a, d.normalized(), distance=d.length + 0.12)
        cerca = None
        for eje in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
            h, _, _, _, o2, _ = scene.ray_cast(dg, a, Vector(eje), distance=0.14)
            cerca = o2 if h else cerca
        for o in (obj if dio else None, cerca):
            if o and not o.name.startswith(("trigo", "mata", "pasto", "fuente", "aire")):
                choques.append((round((f - 1) / FPS, 1), o.name))
    resumen = {}
    for t, n in choques:
        resumen.setdefault(n, []).append(t)
    for n, ts in resumen.items():
        print("CHOQUE", n, ts[0], "-", ts[-1], len(ts))
    print("TOTAL_CHOQUES", len(choques))
    scene.cycles.samples = 24
    scene.render.resolution_percentage = 30
    for f in range(13, CUADROS, 48):
        render(f, os.path.join(AQUI, "render", "prueba_final", f"p{f:04d}.png"))
else:
    scene.frame_set(1)
    ambiente(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "recorrido_casa.blend"), copy=True)
    for f in range(1, CUADROS + 1):
        ruta = os.path.join(CARPETA, f"c{f:04d}.png")
        if os.path.exists(ruta):
            continue
        inicio = time.time()
        render(f, ruta)
        if f % 48 == 1:
            print("AVANCE", f, CUADROS, round(time.time() - inicio, 1), flush=True)
    print("CUADROS_LISTOS", flush=True)
