"""Cocina, detrás de la puerta del comedor.

    blender -b comedor3.blend --python cocina.py [-- prueba]     -> cocina.blend
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from comun import *  # noqa: E402,F403
import comun  # noqa: E402

iniciar("cocina")
PISO, TECHO = 0.615, 3.30
X0, X1, Y0, Y1 = 0.2, 5.14, 6.52, 8.8
nogal, bronce = M("nogal"), M("bronce")
hierro, loza, azul, barro, frasco = M("hierro"), M("loza"), M("loza_azul"), M("barro"), M("frasco")
cobre = material("cobre", (0.42, 0.14, 0.06), 0.32, 0.9)
piedra = material("cubierta", (0.22, 0.20, 0.17), 0.5, grano=(6.0, 120.0))
crema = material("mueble_cocina", (0.30, 0.36, 0.30), 0.55, grano=(5.0, 60.0))

for o in [o for o in bpy.context.scene.objects if o.name.startswith("principal_atras_vidrio_4")]:
    bpy.data.objects.remove(o)
caja("muro_cocina_escalera", X1, X1 + 0.07, Y0, Y1, PISO, TECHO, M("yeso"))
puerta_com = (2.2, PISO, 1.2, 2.2)
pared("coc_tabique", "x", Y0, 1, X0, X1, PISO, TECHO, [puerta_com])
pared("coc_atras", "x", Y1, -1, X0, X1, PISO, TECHO, [(1.8, PISO, 0.95, 2.1), (4.5, 1.35, 1.0, 1.45)])
izq = pared("coc_izq", "y", X0, 1, Y0, Y1, PISO, TECHO)
der = pared("coc_der", "y", X1, -1, Y0, Y1, PISO, TECHO)

# estufa de leña con tubo
caja("estufa", 0.30, 0.95, 7.05, 8.05, PISO + 0.22, PISO + 0.80, hierro, 0.02)
caja("estufa_tapa", 0.27, 0.99, 7.0, 8.1, PISO + 0.80, PISO + 0.84, hierro, 0.008)
for x in (0.34, 0.86):
    for y in (7.09, 7.96):
        torno("estufa_pata", (x, y, PISO), [(0.025, 0), (0.04, 0.05), (0.022, 0.14), (0.04, 0.22)], hierro, 10)
for y in (7.12, 7.62):
    caja("estufa_puerta", 0.95, 0.965, y, y + 0.36, PISO + 0.36, PISO + 0.68, hierro, 0.015)
    tubo("jaladera", [(0.985, y + 0.08, PISO + 0.62), (0.985, y + 0.28, PISO + 0.62)], 0.009, bronce)
tubo("chimenea_estufa", [(0.45, 7.3, PISO + 0.84), (0.45, 7.3, TECHO)], 0.07, hierro)
torno("olla", (0.68, 7.75, PISO + 0.84), [(0, 0), (0.13, 0), (0.15, 0.17), (0.155, 0.18), (0.05, 0.21), (0, 0.23)], cobre)
torno("tetera", (0.6, 7.3, PISO + 0.84), [(0, 0), (0.09, 0), (0.11, 0.07), (0.07, 0.14), (0.02, 0.17), (0, 0.18)], cobre)

# mueble con fregadero bajo la ventana
CX0, CX1, CY0 = 2.65, 5.10, Y1 - 0.62
ALTO = PISO + 0.72
caja("mueble", CX0, CX1, CY0 + 0.04, Y1 - 0.02, PISO + 0.08, ALTO - 0.04, crema, 0.006)
caja("zoclo_mueble", CX0 + 0.03, CX1 - 0.03, CY0 + 0.1, Y1 - 0.02, PISO, PISO + 0.08, nogal)
caja("cubierta", CX0 - 0.03, CX1 + 0.02, CY0, Y1 - 0.015, ALTO - 0.04, ALTO, piedra, 0.006)
for k in range(4):
    a = CX0 + 0.04 + k * 0.605
    caja("mueble_puerta", a, a + 0.57, CY0 + 0.022, CY0 + 0.04, PISO + 0.13, ALTO - 0.09, crema, 0.012)
    torno("perilla_c", (a + 0.50, CY0 + 0.005, PISO + 0.46), [(0, -0.018), (0.018, 0), (0, 0.018)], bronce, 10)
cubierta = bpy.data.objects["cubierta"]
restar(cubierta, 4.15, 4.85, CY0 + 0.08, CY0 + 0.50, ALTO - 0.06, ALTO + 0.02)
for x0, x1, y0, y1, z0 in ((4.15, 4.85, CY0 + 0.08, CY0 + 0.50, -0.20), (4.15, 4.17, CY0 + 0.08, CY0 + 0.50, -0.19),
                           (4.83, 4.85, CY0 + 0.08, CY0 + 0.50, -0.19), (4.17, 4.83, CY0 + 0.08, CY0 + 0.10, -0.19),
                           (4.17, 4.83, CY0 + 0.48, CY0 + 0.50, -0.19)):
    caja("fregadero", x0, x1, y0, y1, ALTO + z0, ALTO + (z0 + 0.02 if x1 - x0 > 0.5 and y1 - y0 > 0.3 else 0.003), loza)
tubo("llave", [(4.5, Y1 - 0.07, ALTO), (4.5, Y1 - 0.07, ALTO + 0.18), (4.5, Y1 - 0.14, ALTO + 0.23),
               (4.5, Y1 - 0.24, ALTO + 0.18)], 0.016, bronce)
caja("tabla_picar", 3.45, 3.95, CY0 + 0.12, CY0 + 0.44, ALTO, ALTO + 0.025, nogal, 0.008)
blando("pan", (3.7, CY0 + 0.28, ALTO + 0.085), (0.28, 0.16, 0.13), material("pan", (0.35, 0.17, 0.05), 0.75, grano=(14.0, 60.0)), 0.75)
for k, x in enumerate((2.8, 3.02, 3.22)):
    torno("bote", (x, Y1 - 0.2, ALTO), [(0, 0), (0.07, 0), (0.075, 0.18 + 0.03 * k), (0.045, 0.2 + 0.03 * k), (0, 0.23 + 0.03 * k)], loza if k % 2 else barro)

# repisas con frascos y sartenes colgados
for z in (PISO + 1.25, PISO + 1.68):
    caja("repisa_coc", X1 - 0.24, X1, 6.75, 8.05, z, z + 0.028, nogal, 0.004)
    y = 6.88
    while y < 7.95:
        if rnd.random() < 0.55:
            torno("frasco_c", (X1 - 0.13, y, z + 0.028), [(0, 0), (0.055, 0), (0.058, 0.15), (0.036, 0.17), (0.04, 0.2), (0, 0.2)], frasco)
        else:
            torno("cuenco", (X1 - 0.13, y, z + 0.028), [(0, 0), (0.05, 0), (0.09, 0.07), (0.075, 0.07), (0.04, 0.012), (0, 0.012)], loza if y > 7.4 else azul)
        y += rnd.uniform(0.17, 0.24)
tubo("barra_sartenes", [(X0 + 0.06, 6.75, PISO + 1.85), (X0 + 0.06, 8.35, PISO + 1.85)], 0.012, hierro)
for k, y in enumerate((6.95, 7.6, 8.15)):
    r = 0.13 - 0.015 * k
    tubo("mango", [(X0 + 0.075, y, PISO + 1.85), (X0 + 0.075, y, PISO + 1.55)], 0.012, hierro)
    o = torno("sarten", (0, 0, 0), [(0, 0), (r * 0.8, 0), (r, 0.045), (r * 0.9, 0.045), (r * 0.7, 0.01), (0, 0.01)], hierro if k else cobre)
    o.location, o.rotation_euler = (X0 + 0.04, y, PISO + 1.55 - r), (0, math.radians(90), 0)

# mesita de trabajo
caja("mesita_tapa", 1.75, 2.35, 6.72, 7.32, PISO + 0.70, PISO + 0.74, nogal, 0.006)
for x in (1.8, 2.3):
    for y in (6.77, 7.27):
        torno("mesita_pata", (x, y, PISO), [(0.02, 0), (0.03, 0.3), (0.022, 0.5), (0.032, 0.70)], nogal, 10)
jarra_ = torno("cantaro", (2.05, 7.0, PISO + 0.74), [(0, 0), (0.07, 0), (0.11, 0.09), (0.05, 0.21), (0.065, 0.26), (0, 0.24)], barro)

luz_area("luz_coc_ventana", (4.5, Y1 + 0.12, 2.07), (0, -1, -0.2), 1.0, 1.45, 22.0, (1.0, 0.80, 0.58))
luz_area("luz_coc_relleno", (2.6, 7.4, TECHO - 0.15), (0, 0, -1), 1.6, 1.0, 12.0)

vistas = [
    ("estufa", camara("cam_coc_estufa", (3.7, 6.85, 2.15), (0.45, 7.9, 1.25), 20)),
    ("fregadero", camara("cam_coc_freg", (0.75, 6.75, 2.15), (4.7, 8.6, 1.35), 20)),
]
terminar(vistas, "cocina", "cocina.blend", 0.95)
