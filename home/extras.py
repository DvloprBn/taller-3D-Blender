"""Granero y tractor, y vistas del exterior con la casa ya amueblada. Produce casa.blend (escena completa).

    blender -b alta.blend --python extras.py [-- prueba]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from comun import *  # noqa: E402,F403
import comun  # noqa: E402

iniciar("extras")
rojo = material("granero_rojo", (0.17, 0.030, 0.018), 0.85, grano=(3.0, 45.0))
blanco = material("granero_marco", (0.55, 0.52, 0.45), 0.8, grano=(4.0, 60.0))
lamina = material("granero_techo", (0.085, 0.075, 0.07), 0.6, 0.4, grano=(2.0, 30.0))
oscuro = material("hueco_oscuro", (0.006, 0.004, 0.003), 1.0)
pintura = material("tractor_pintura", (0.045, 0.11, 0.06), 0.45, 0.3, grano=(5.0, 40.0))
goma = material("goma", (0.012, 0.012, 0.012), 0.85)
rin = material("tractor_rin", (0.45, 0.24, 0.02), 0.55, 0.3)
hierro, bronce = M("hierro"), M("bronce")

GX, GY, ANCHO, FONDO = 26.0, 12.0, 8.0, 11.0        # granero: centro en x, frente en y
for o in list(bpy.context.scene.objects):
    if o.name.startswith(("trigo", "mata", "pasto", "hierba")) and \
            GX - ANCHO / 2 - 3 < o.location.x < GX + ANCHO / 2 + 3 and GY - 5 < o.location.y < GY + FONDO + 3:
        bpy.data.objects.remove(o)
    elif o.name.startswith(("trigo", "mata")) and (o.location.x - 13.2) ** 2 + (o.location.y - 8.5) ** 2 < 11:
        bpy.data.objects.remove(o)                    # claro para el tractor

perfil = [(-4.0, 0), (4.0, 0), (4.0, 3.4), (2.8, 5.3), (0, 6.5), (-2.8, 5.3), (-4.0, 3.4)]
n = len(perfil)
v = [(GX + x, y, z) for y in (GY, GY + FONDO) for x, z in perfil]
f = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
pieza("granero_muros", v, f, rojo, False)
techo = Lote("granero_techo", comun.col, lamina)
for (x0, z0), (x1, z1) in (((-4.3, 3.15), (-2.8, 5.35)), ((-2.8, 5.35), (0, 6.58)),
                           ((0, 6.58), (2.8, 5.35)), ((2.8, 5.35), (4.3, 3.15))):
    techo.hexa([(GX + x0, GY - 0.45, z0), (GX + x1, GY - 0.45, z1), (GX + x1, GY + FONDO + 0.45, z1),
                (GX + x0, GY + FONDO + 0.45, z0), (GX + x0, GY - 0.45, z0 + 0.14), (GX + x1, GY - 0.45, z1 + 0.14),
                (GX + x1, GY + FONDO + 0.45, z1 + 0.14), (GX + x0, GY + FONDO + 0.45, z0 + 0.14)])
techo.cerrar()
# duelas verticales, esquinas y puertas
x = -3.7
while x < 3.8:
    alto = 3.4 if abs(x) > 2.8 else 5.3
    caja("liston", GX + x, GX + x + 0.05, GY - 0.025, GY, 0.05, alto, rojo)
    x += 0.32
for x in (-4.04, 3.9):
    caja("esquinero", GX + x, GX + x + 0.14, GY - 0.05, GY + 0.1, 0, 3.4, blanco)


def liston(x0, z0, x1, z1, d=0.09, grosor=0.14):
    a, b = Vector((GX + x0, 0, z0)), Vector((GX + x1, 0, z1))
    u = (b - a).normalized()
    p = Vector((-u.z, 0, u.x)) * grosor / 2
    lote = Lote("marco_granero", comun.col, blanco)
    lote.hexa([(q.x, y, q.z) for y in (GY - d, GY - 0.02) for q in (a - p, b - p, b + p, a + p)])
    lote.cerrar()


for s in (-1, 1):
    x0, x1 = sorted((s * 0.03, s * 1.75))
    caja("porton", GX + x0, GX + x1, GY - 0.07, GY, 0.05, 3.0, rojo)
    for z in (0.12, 1.5, 2.9):
        liston(x0, z, x1, z, 0.11)
    for x in (x0 + 0.07, x1 - 0.07):
        liston(x, 0.05, x, 3.0, 0.11)
    liston(x0 + 0.1, 0.15, x1 - 0.1, 1.45, 0.10)
    liston(x0 + 0.1, 2.85, x1 - 0.1, 1.55, 0.10)
caja("tapanco", GX - 0.7, GX + 0.7, GY - 0.06, GY, 3.75, 4.9, oscuro)
for a in ((-0.75, 3.72, 0.75, 3.72), (-0.75, 4.93, 0.75, 4.93), (-0.72, 3.72, -0.72, 4.93), (0.72, 3.72, 0.72, 4.93)):
    liston(*a)
for (x0, z0), (x1, z1) in (((-4.2, 3.3), (-2.75, 5.35)), ((-2.75, 5.35), (0, 6.55)),
                           ((0, 6.55), (2.75, 5.35)), ((2.75, 5.35), (4.2, 3.3))):
    liston(x0, z0, x1, z1, 0.47, 0.2)

# ---------------------------------------------------------------- tractor
raiz = bpy.data.objects.new("tractor", None)
comun.col.objects.link(raiz)
partes = []


def rueda(x, y, r, ancho):
    for nombre, perfil_, mat in (
            ("llanta", [(r * 0.62, -ancho / 2), (r * 0.9, -ancho / 2), (r, -ancho / 4), (r, ancho / 4), (r * 0.9, ancho / 2), (r * 0.62, ancho / 2), (r * 0.62, -ancho / 2)], goma),
            ("rin", [(0, -ancho * 0.15), (r * 0.62, -ancho * 0.35), (r * 0.62, ancho * 0.35), (0, ancho * 0.15)], rin)):
        o = torno(nombre, (0, 0, 0), perfil_, mat, 32)
        o.location, o.rotation_euler = (x, y, r), (math.radians(90), 0, 0)
        partes.append(o)
    for k in range(16):                                                    # tacos
        a = k * math.pi / 8
        o = caja("taco", -r * 0.045, r * 0.045, -ancho * 0.42, ancho * 0.42, r * 0.97, r * 1.05, goma)
        o.location, o.rotation_euler = (x, y, r), (0, a, 0)
        partes.append(o)


for y in (-0.72, 0.72):
    rueda(-0.75, y, 0.78, 0.34)
    rueda(1.35, y * 0.82, 0.40, 0.20)
partes += [
    caja("chasis", -1.0, 1.65, -0.22, 0.22, 0.55, 0.80, hierro, 0.03),
    caja("cofre", 0.15, 1.62, -0.30, 0.30, 0.80, 1.36, pintura, 0.14),
    caja("parrilla", 1.60, 1.66, -0.24, 0.24, 0.84, 1.28, hierro, 0.02),
    caja("base_asiento", -0.75, 0.15, -0.34, 0.34, 0.80, 0.98, pintura, 0.05),
    blando("asiento", (-0.82, 0, 1.16), (0.38, 0.42, 0.12), hierro, 0.4),
    caja("respaldo", -1.06, -0.98, -0.2, 0.2, 1.16, 1.50, hierro, 0.04),
    tubo("columna", [(0.14, 0, 1.28), (-0.22, 0, 1.52)], 0.025, hierro),
    tubo("escape", [(0.85, 0.2, 1.3), (0.85, 0.2, 2.05)], 0.045, hierro),
    tubo("eje_del", [(1.35, -0.6, 0.4), (1.35, 0.6, 0.4)], 0.05, hierro),
    tubo("eje_tras", [(-0.75, -0.6, 0.78), (-0.75, 0.6, 0.78)], 0.07, hierro),
]
for y in (-0.72, 0.72):
    partes.append(tubo("salpicadera", [(-0.75 + 0.9 * math.cos(a), y, 0.78 + 0.9 * math.sin(a))
                                       for a in (math.radians(g) for g in range(35, 146, 11))], 0.10, pintura))
volante = [(-0.22 + 0.2 * math.cos(a) * 0.55, 0.2 * math.sin(a), 1.53 + 0.2 * math.cos(a) * 0.83)
           for a in (k * math.pi / 10 for k in range(21))]
partes.append(tubo("volante", volante, 0.016, hierro))
for o in partes:
    o.parent = raiz
raiz.location, raiz.rotation_euler.z = (13.2, 8.5, 0.02), math.radians(-118)

# ---------------------------------------------------------------- exterior: se repone el sol del atardecer
sol = bpy.data.objects["sol"]
sol.rotation_euler = (math.radians(77), 0, math.radians(-48))
sol.data.energy, sol.data.color, sol.data.angle = 5.2, (1.0, 0.62, 0.33), math.radians(1.2)

vistas = [(n, bpy.data.objects[f"cam_{n}"]) for n in ("portada", "aerea", "lateral", "atras")]
vistas.append(("granero", camara("cam_granero", (13.0, -9.0, 4.2), (23.0, 13.0, 2.4), 32)))
# por fuera, las luces de los interiores se apagan para el render y se reponen en el archivo
interiores_ = [o for o in bpy.context.scene.objects if o.type == "LIGHT" and o.name.startswith("luz_")]
for o in interiores_:
    o.hide_render = True
terminar(vistas, "casa", "casa.blend", 0.0)
for o in interiores_:
    o.hide_render = False
bpy.context.scene.view_settings.exposure = 0.95
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(comun.AQUI, "casa.blend"), copy=True)
