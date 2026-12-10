"""Comedor y entrada. Fase 1: los cuartos. Fase 2: escalera y muebles.

Uso, desde esta carpeta (necesita sala.blend, que genera interiores.py):
    blender -b sala.blend --python comedor.py                 (renders finales, GPU)
    blender -b sala.blend --python comedor.py -- prueba       (vista rápida con el procesador)

Guarda comedor.blend (toda la planta baja) y render/comedor2-*.png. No modifica sala.blend.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import materiales  # noqa: E402
from detalles import Lote, Muro, quitar  # noqa: E402

# ---------------------------------------------------------------- medidas
PISO, TECHO, FRISO = 0.615, 3.30, 1.20
X0, X1 = 0.2, 6.3                  # muro con la entrada y muro derecho
Y0, Y1 = 0.2, 8.8                  # muro del frente y muro trasero
TAB_Y, TAB_X1 = 6.4, 5.2           # tabique de la cocina; a su derecha sube la escalera
PASO_Y0, PASO_Y1, PASO_Z = 3.6, 5.8, 2.85          # paso entrada - comedor
COCINA_X0, COCINA_X1, COCINA_Z = 1.6, 2.8, PISO + 2.2
# entrada (el espacio a la derecha de la sala, ya con acabados en sala.blend)
EX0, EX1, EY0, EY1 = -3.18, -0.2, 2.4, 8.0

rnd = random.Random(31)
scene = bpy.context.scene
col = bpy.data.collections.new("comedor")
scene.collection.children.link(col)
M = bpy.data.materials
papel, friso, moldura = M["papel"], M["friso"], M["moldura"]
yeso = M["yeso"]
duelas = [M[f"duela_{i}"] for i in (1, 2, 3)]


def restar(objeto, x0, x1, y0, y1, z0, z1):
    c = Lote("cortador", col, M["mortero"])
    c.caja(x0, x1, y0, y1, z0, z1)
    cortador = c.cerrar()
    mod = objeto.modifiers.new("resta", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cortador
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.meshes.remove(cortador.data)


def duela(nombre, x0, x1, y0, y1):
    lote = Lote(nombre, col, *duelas)
    y = y0
    while y < y1 - 0.001:
        x = x0 - rnd.uniform(0, 1.2)
        ancho = min(0.15, y1 - y)
        while x < x1:
            largo = rnd.uniform(1.1, 2.4)
            a, b = max(x, x0), min(x + largo - 0.004, x1)
            if b - a > 0.01:
                lote.caja(a, b, y, y + ancho - 0.004, PISO - 0.015, PISO, rnd.randrange(3))
            x += largo
        y += 0.15
    lote.cerrar()


def pared(nombre, muro, ini, fin, huecos):
    """Friso de tablas, papel, zoclo, moldura y marcos. huecos = (centro, z0, ancho, alto)."""
    lote = Lote(nombre, col, papel, friso, moldura)
    cortes = sorted({PISO, FRISO, TECHO,
                     *(z for _, z0, _, al in huecos for z in (z0, min(z0 + al, TECHO)))})
    for b0, b1 in zip(cortes, cortes[1:]):
        medio = (b0 + b1) / 2
        tramos = [(ini, fin)]
        for c, z0, an, al in huecos:
            if z0 < medio < z0 + al:
                tramos = quitar(tramos, c - an / 2, c + an / 2)
        for a0, a1 in tramos:
            if medio > FRISO:
                muro.pieza(lote, a0, a1, b0, b1, 0, 0.004)
                continue
            a = a0
            while a < a1 - 0.02:
                muro.pieza(lote, a, min(a + 0.134, a1), b0, b1, 0, 0.014, 1)
                a += 0.14
    for z0_, z1_, d in ((PISO, PISO + 0.13, 0.030), (FRISO, FRISO + 0.035, 0.026),
                        (FRISO + 0.035, FRISO + 0.06, 0.045)):
        tramos = [(ini, fin)]
        for c, z0, an, al in huecos:
            if z0 < z1_ and z0 + al > z0_:
                tramos = quitar(tramos, c - an / 2 - 0.09, c + an / 2 + 0.09)
        for a0, a1 in tramos:
            muro.pieza(lote, a0, a1, z0_, z1_, 0, d, 2)
    for d, alto in ((0.09, 0.04), (0.055, 0.09), (0.03, 0.13)):              # cornisa
        muro.pieza(lote, ini, fin, TECHO - alto, TECHO, 0, d, 2)
    for c, z0, an, al in huecos:
        a0, a1, z1 = c - an / 2, c + an / 2, z0 + al
        muro.pieza(lote, a0 - 0.09, a0, z0, z1, 0, 0.038, 2)
        muro.pieza(lote, a1, a1 + 0.09, z0, z1, 0, 0.038, 2)
        muro.pieza(lote, a0 - 0.11, a1 + 0.11, z1, z1 + 0.11, 0, 0.046, 2)
        muro.pieza(lote, a0 - 0.13, a1 + 0.13, z1 + 0.11, z1 + 0.135, 0, 0.07, 2)
        if z0 > PISO:                                                      # repisa de ventana
            muro.pieza(lote, a0 - 0.12, a1 + 0.12, z0 - 0.035, z0, -0.03, 0.09, 2)
            muro.pieza(lote, a0 - 0.09, a1 + 0.09, z0 - 0.095, z0 - 0.035, 0, 0.03, 2)
    lote.cerrar()


# ---------------------------------------------------------------- abrir el paso y las ventanas
for nombre in ("ala_muros", "principal_muros"):
    restar(bpy.data.objects[nombre], -0.25, 0.25, PASO_Y0, PASO_Y1, PISO - 0.015, PASO_Z)
for o in [o for o in scene.objects if o.name.startswith(
        ("ala_frente_vidrio_4", "principal_frente_vidrio_2", "principal_frente_vidrio_3",
         "principal_derecha_vidrio_1", "principal_derecha_vidrio_2"))]:
    bpy.data.objects.remove(o)
if "entrada_muro_fondo" in bpy.data.objects:              # se rehace con el paso
    bpy.data.objects.remove(bpy.data.objects["entrada_muro_fondo"])
paso = (( PASO_Y0 + PASO_Y1) / 2, PISO, PASO_Y1 - PASO_Y0, PASO_Z - PISO)
pared("entrada_muro_paso", Muro("e_paso", "y", EX1, -1, None), EY0, EY1, [paso])

# ---------------------------------------------------------------- piso y techo
duela("comedor_duela", X0, X1, Y0, Y1)
duela("paso_duela", EX1, X0, PASO_Y0, PASO_Y1)
lote = Lote("comedor_techo", col, yeso, moldura)
lote.caja(X0, X1, Y0, Y1, TECHO, TECHO + 0.06)
lote.caja(EX1 - 0.012, X0 + 0.012, PASO_Y0, PASO_Y1, PASO_Z - 0.018, PASO_Z + 0.02, 1)
for a, b in ((PASO_Y0, PASO_Y0 + 0.018), (PASO_Y1 - 0.018, PASO_Y1)):                  # jambas
    lote.caja(EX1 - 0.012, X0 + 0.012, a, b, PISO, PASO_Z - 0.018, 1)
lote.cerrar()

# ---------------------------------------------------------------- muros
pared("comedor_frente", Muro("c_frente", "x", Y0, 1, None), X0, X1,
      [(2.8, 1.35, 0.80, 1.45), (3.7, 1.35, 0.80, 1.45)])
pared("comedor_derecho", Muro("c_derecha", "y", X1, -1, None), Y0, Y1,
      [(2.3, 1.35, 1.0, 1.45)])
pared("comedor_entrada", Muro("c_izq", "y", X0, 1, None), Y0, TAB_Y, [paso])

cocina = ((COCINA_X0 + COCINA_X1) / 2, PISO, COCINA_X1 - COCINA_X0, COCINA_Z - PISO)
lote = Lote("comedor_tabique", col, friso, moldura)
for x0_, x1_, z0_ in ((X0, COCINA_X0, PISO), (COCINA_X1, TAB_X1, PISO), (COCINA_X0, COCINA_X1, COCINA_Z)):
    lote.caja(x0_, x1_, TAB_Y, TAB_Y + 0.12, z0_, TECHO)
lote.caja(TAB_X1 - 0.07, TAB_X1 + 0.02, TAB_Y - 0.03, TAB_Y + 0.15, PISO, TECHO, 1)   # remate
lote.cerrar()
pared("comedor_cocina", Muro("c_tab", "x", TAB_Y, -1, None), X0, TAB_X1 - 0.07, [cocina])

# ---------------------------------------------------------------- luz y cámaras
def luz_area(nombre, pos, hacia, ancho, alto, energia, color):
    luz = bpy.data.lights.new(nombre, "AREA")
    luz.shape, luz.size, luz.size_y = "RECTANGLE", ancho, alto
    luz.energy, luz.color = energia, color
    o = bpy.data.objects.new(nombre, luz)
    o.location = pos
    o.rotation_euler = Vector(hacia).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    col.objects.link(o)


# ---------------------------------------------------------------- fase 2: escalera
nogal, bronce, laca = M["nogal"], M["bronce"], M["laca_blanca"]
ESC_X0, ESC_X1 = TAB_X1 + 0.02, X1
ESC_Y0, HUELLA, N = 4.30, 0.27, 15
CONTRA = (TECHO + 0.20 - PISO) / N                     # sube hasta el piso de arriba
HUECO_Y0, HUECO_Y1, ALTO = 4.75, ESC_Y0 + N * HUELLA + 0.35, 5.5


def pieza(nombre, v, f, mat, suave=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [suave] * len(me.polygons))
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    return o


def torno(nombre, centro, perfil, mat, lados=24):
    """Sólido de revolución. perfil = [(radio, altura relativa)]."""
    v, f = [], []
    for r, z in perfil:
        for k in range(lados):
            a = 2 * math.pi * k / lados
            v.append((centro[0] + r * math.cos(a), centro[1] + r * math.sin(a), centro[2] + z))
    for i in range(len(perfil) - 1):
        p = i * lados
        for k in range(lados):
            f.append((p + k, p + (k + 1) % lados, p + lados + (k + 1) % lados, p + lados + k))
    return pieza(nombre, v, f, mat)


def tubo(nombre, puntos, radio, mat):
    curva = bpy.data.curves.new(nombre, "CURVE")
    curva.dimensions, curva.bevel_depth, curva.use_fill_caps = "3D", radio, True
    tramo = curva.splines.new("POLY")
    tramo.points.add(len(puntos) - 1)
    for punto, co in zip(tramo.points, puntos):
        punto.co = (*co, 1)
    curva.materials.append(mat)
    o = bpy.data.objects.new(nombre, curva)
    col.objects.link(o)
    return o


# el techo se abre sobre la escalera y se cierra el cubo hasta arriba
restar(bpy.data.objects["comedor_techo"], ESC_X0 - 0.02, X1 + 0.05, HUECO_Y0, HUECO_Y1,
       TECHO - 0.1, TECHO + 0.1)
cubo = Lote("escalera_cubo", col, papel, moldura, yeso)
cubo.caja(ESC_X0 - 0.12, ESC_X0 - 0.02, HUECO_Y0, HUECO_Y1, TECHO + 0.06, ALTO)
cubo.caja(X1 - 0.004, X1 + 0.05, HUECO_Y0, HUECO_Y1, TECHO, ALTO)
cubo.caja(ESC_X0 - 0.12, X1, HUECO_Y0 - 0.1, HUECO_Y0, TECHO + 0.06, ALTO)
cubo.caja(ESC_X0 - 0.12, X1, HUECO_Y1, HUECO_Y1 + 0.1, TECHO, ALTO)
cubo.caja(ESC_X0 - 0.12, X1 + 0.05, HUECO_Y0 - 0.1, HUECO_Y1 + 0.1, ALTO, ALTO + 0.05, 2)
cubo.caja(ESC_X0 - 0.02, ESC_X0, HUECO_Y0, HUECO_Y1, TECHO - 0.02, TECHO + 0.09, 1)    # canto
cubo.cerrar()

peld = Lote("escalera", col, nogal, moldura, friso)
for i in range(N):
    y, z = ESC_Y0 + i * HUELLA, PISO + (i + 1) * CONTRA
    peld.caja(ESC_X0, X1, y - 0.03, y + HUELLA, z - 0.04, z, 0)                # huella
    peld.caja(ESC_X0 + 0.01, X1, y, y + 0.025, z - CONTRA, z - 0.04, 1)        # contrahuella
    peld.caja(ESC_X0, ESC_X0 + 0.03, y, y + HUELLA, PISO, z - 0.04, 2)         # costado
peld.cerrar()

# poste torneado, balaustres y pasamanos
px, py = ESC_X0 + 0.04, ESC_Y0 - 0.07
base = Lote("poste_base", col, nogal)
base.caja(px - 0.07, px + 0.07, py - 0.07, py + 0.07, PISO, PISO + 0.30)
base.caja(px - 0.065, px + 0.065, py - 0.065, py + 0.065, PISO + 0.93, PISO + 1.12)
base.cerrar()
torno("poste_fuste", (px, py, PISO + 0.30),
      [(0.062, 0), (0.040, 0.05), (0.058, 0.10), (0.036, 0.16), (0.052, 0.34),
       (0.034, 0.52), (0.055, 0.57), (0.040, 0.63)], nogal)
torno("poste_remate", (px, py, PISO + 1.12),
      [(0.080, 0), (0.080, 0.02), (0.030, 0.04), (0.058, 0.09), (0.050, 0.13), (0.0, 0.16)], nogal)


def altura_baranda(y):
    return PISO + CONTRA + (y - ESC_Y0) / HUELLA * CONTRA + 0.86


fin = ESC_Y0 + (TAB_Y - 0.03 - ESC_Y0)                  # el pasamanos muere en el tabique
y = ESC_Y0 + 0.07
i = 0
while y < fin - 0.03:
    pie = PISO + (int((y - ESC_Y0) / HUELLA) + 1) * CONTRA
    alto = altura_baranda(y) - pie
    torno("balaustre", (px, y, pie),
          [(0.018, 0), (0.018, 0.10), (0.011, 0.13), (0.021, alto * 0.42),
           (0.010, alto * 0.75), (0.014, alto)], nogal, 12)
    y += HUELLA / 2
tubo("pasamanos", [(px, py, PISO + 1.02), (px, ESC_Y0, altura_baranda(ESC_Y0)),
                   (px, fin, altura_baranda(fin))], 0.032, nogal)
luz_area("luz_escalera", (5.75, 7.6, ALTO - 0.15), (0, -0.2, -1), 0.8, 1.2, 14.0, (1.0, 0.82, 0.62))

# ---------------------------------------------------------------- mesa
MX, MY, LARGO, ANCHO = 2.85, 3.35, 2.10, 1.05          # larga en x
tapa = Lote("mesa_tapa", col, nogal)
for k in range(6):
    a = MY - ANCHO / 2 + k * ANCHO / 6
    tapa.caja(MX - LARGO / 2, MX + LARGO / 2, a, a + ANCHO / 6 - 0.003, PISO + 0.735, PISO + 0.775)
for dx0, dx1, dy0, dy1 in ((-0.93, 0.93, -0.43, -0.405), (-0.93, 0.93, 0.405, 0.43),
                           (-0.93, -0.905, -0.405, 0.405), (0.905, 0.93, -0.405, 0.405)):
    tapa.caja(MX + dx0, MX + dx1, MY + dy0, MY + dy1, PISO + 0.63, PISO + 0.735)
tapa.cerrar()
for sx in (-1, 1):
    for sy in (-1, 1):
        torno("mesa_pata", (MX + sx * 0.91, MY + sy * 0.41, PISO),
              [(0.0, 0), (0.028, 0), (0.040, 0.06), (0.025, 0.11), (0.048, 0.28), (0.030, 0.52),
               (0.050, 0.57), (0.034, 0.63), (0.048, 0.64), (0.048, 0.735)], nogal)


# ---------------------------------------------------------------- sillas (una malla, seis copias)
def silla_modelo():
    antes = set(col.objects)
    asiento = Lote("silla_asiento", col, nogal)
    asiento.caja(-0.22, 0.22, -0.21, 0.21, 0.445, 0.48)
    for x in (-0.19, 0.19):                                            # largueros del respaldo
        asiento.hexa([(x - 0.02, -0.21, 0.48), (x + 0.02, -0.21, 0.48), (x + 0.02, -0.175, 0.48),
                      (x - 0.02, -0.175, 0.48), (x - 0.02, -0.275, 1.02), (x + 0.02, -0.275, 1.02),
                      (x + 0.02, -0.245, 1.02), (x - 0.02, -0.245, 1.02)])
    asiento.caja(-0.215, 0.215, -0.285, -0.245, 0.92, 1.01)             # copete
    asiento.caja(-0.17, 0.17, -0.235, -0.215, 0.62, 0.66)
    asiento.cerrar()
    for x in (-0.18, 0.18):
        for y in (-0.17, 0.17):
            torno("silla_pata", (x, y, 0),
                  [(0.0, 0), (0.018, 0), (0.024, 0.12), (0.017, 0.16), (0.028, 0.32), (0.024, 0.445)],
                  nogal, 12)
        tubo("silla_travesano", [(x, -0.17, 0.16), (x, 0.17, 0.16)], 0.011, nogal)
    tubo("silla_travesano", [(-0.18, 0, 0.16), (0.18, 0, 0.16)], 0.011, nogal)
    for x in (-0.085, 0.0, 0.085):                                     # barrotes
        tubo("silla_barrote", [(x, -0.226, 0.65), (x, -0.262, 0.93)], 0.010, nogal)
    return [o for o in col.objects if o not in antes]


modelo = silla_modelo()
lugares = [(MX - 0.5, MY - 0.70, 4), (MX + 0.5, MY - 0.66, -3), (MX - 0.5, MY + 0.68, 183),
           (MX + 0.5, MY + 0.74, 174), (MX - 1.30, MY, -86), (MX + 1.38, MY + 0.04, 98)]
for n, (x, y, giro) in enumerate(lugares):
    a = math.radians(giro)
    for o in modelo:
        c = o if n == 0 else o.copy()
        if n:
            col.objects.link(c)
        if n == 0:
            continue
        base_ = Vector(o.location)
        c.location = (x + base_.x * math.cos(a) - base_.y * math.sin(a),
                      y + base_.x * math.sin(a) + base_.y * math.cos(a), PISO)
        c.rotation_euler.z = a
x, y, giro = lugares[0]
for o in modelo:
    o.location, o.rotation_euler.z = (x, y, PISO), math.radians(giro)

# ---------------------------------------------------------------- candil
cz = 2.30
tubo("candil_cadena", [(MX, MY, TECHO), (MX, MY, cz + 0.22)], 0.008, bronce)
torno("candil_roseton", (MX, MY, TECHO - 0.04), [(0.0, 0), (0.07, 0.01), (0.09, 0.04)], bronce)
torno("candil_cuerpo", (MX, MY, cz - 0.12),
      [(0.0, 0), (0.025, 0.03), (0.012, 0.06), (0.075, 0.13), (0.03, 0.20), (0.018, 0.30), (0.0, 0.35)], bronce)
cera = M["moldura"]
for k in range(6):
    a = 2 * math.pi * k / 6 + 0.3
    dx, dy = math.cos(a), math.sin(a)
    tubo("candil_brazo", [(MX + dx * r, MY + dy * r, cz + h) for r, h in
                          ((0.04, 0.0), (0.12, -0.08), (0.23, -0.10), (0.31, -0.05), (0.33, 0.04))],
         0.010, bronce)
    p = (MX + dx * 0.33, MY + dy * 0.33, cz + 0.04)
    torno("candil_plato", p, [(0.0, 0), (0.045, 0.008), (0.05, 0.022), (0.016, 0.026)], bronce, 16)
    torno("candil_vela", (p[0], p[1], p[2] + 0.02), [(0.014, 0), (0.014, 0.10), (0.0, 0.106)], cera, 10)

# ---------------------------------------------------------------- entrada: banca y perchero
BX0, BX1, BY0, BY1 = EX1 - 0.46, EX1 - 0.03, 6.10, 7.45
banca = Lote("banca", col, nogal)
banca.caja(BX0, BX1, BY0, BY1, PISO + 0.43, PISO + 0.47)
for a in (BY0, BY1 - 0.05):
    banca.caja(BX0 + 0.02, BX1, a, a + 0.05, PISO, PISO + 0.43)
    banca.caja(BX0 + 0.02, BX1, a, a + 0.05, PISO + 0.64, PISO + 0.68)          # brazo
    banca.caja(BX0 + 0.04, BX0 + 0.09, a, a + 0.05, PISO + 0.47, PISO + 0.64)
    banca.caja(BX1 - 0.05, BX1, a, a + 0.05, PISO + 0.47, PISO + 0.98)
banca.caja(BX1 - 0.035, BX1, BY0 + 0.05, BY1 - 0.05, PISO + 0.88, PISO + 0.98)
y = BY0 + 0.13
while y < BY1 - 0.12:
    banca.caja(BX1 - 0.025, BX1 - 0.005, y, y + 0.05, PISO + 0.47, PISO + 0.88)
    y += 0.13
banca.caja(BX0 + 0.05, BX0 + 0.08, BY0 + 0.05, BY1 - 0.05, PISO + 0.12, PISO + 0.17)
banca.cerrar()

rx, ry = -0.42, 2.68
torno("perchero_poste", (rx, ry, PISO),
      [(0.0, 0.06), (0.05, 0.07), (0.028, 0.16), (0.040, 0.40), (0.022, 0.55), (0.028, 1.55),
       (0.045, 1.62), (0.022, 1.68), (0.038, 1.74), (0.0, 1.79)], nogal)
for k in range(4):
    a = 2 * math.pi * k / 4 + 0.6
    dx, dy = math.cos(a), math.sin(a)
    tubo("perchero_pie", [(rx + dx * r, ry + dy * r, PISO + h) for r, h in
                          ((0.02, 0.22), (0.11, 0.11), (0.21, 0.02))], 0.018, nogal)
    tubo("perchero_gancho", [(rx + dx * r, ry + dy * r, PISO + h) for r, h in
                             ((0.02, 1.50), (0.10, 1.52), (0.14, 1.58), (0.15, 1.64))], 0.012, bronce)

calida, tenue = (1.0, 0.80, 0.58), (1.0, 0.86, 0.70)
for x in (2.8, 3.7):
    luz_area("luz_c_ventana", (x, Y0 - 0.12, 2.07), (0, 1, -0.2), 0.8, 1.45, 8.0, calida)
for y in (2.3,):
    luz_area("luz_c_ventana", (X1 + 0.12, y, 2.07), (-1, 0, -0.2), 1.0, 1.45, 12.0, calida)
luz_area("luz_c_relleno", (3.0, 3.4, TECHO - 0.15), (0, 0, -1), 2.5, 2.5, 14.0, tenue)
luz_area("luz_entrada_ventana", (-0.95, EY0 - 0.12, 2.02), (0, 1, -0.2), 0.9, 1.45, 8.0, calida)
luz_area("luz_cocina", (2.4, 7.8, TECHO - 0.2), (0, -0.4, -1), 1.0, 1.0, 5.0, tenue)


def camara(nombre, posicion, punto, lente):
    cam = bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lente, 0.05, 1000
    cam.location = posicion
    cam.rotation_euler = (Vector(punto) - cam.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    return cam


vistas = {
    "comedor": camara("cam_comedor", (0.45, 0.75, 2.20), (4.7, 6.2, 1.55), 18),
    "paso": camara("cam_comedor_paso", (6.05, 1.0, 2.20), (0.2, 4.8, 1.55), 20),
    "mesa": camara("cam_mesa", (0.85, 1.05, 2.05), (3.5, 4.1, 1.25), 24),
    "escalera": camara("cam_escalera", (2.5, 1.7, 2.15), (5.6, 5.5, 1.75), 24),
    "banca": camara("cam_banca", (-2.85, 5.0, 1.95), (-0.35, 6.85, 1.1), 24),
    "entrada": camara("cam_entrada", (-2.45, 7.3, 2.20), (-1.0, 2.4, 1.45), 20),
}

prueba = "prueba" in sys.argv
if prueba:
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples = "CPU", 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 640, 360
else:
    materiales.usar_cycles(scene, muestras=384)
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.view_settings.exposure = 0.85
carpeta = "prueba_comedor" if prueba else ""
for nombre, cam in vistas.items():
    scene.camera = cam
    scene.render.filepath = os.path.join(AQUI, "render", carpeta, f"comedor2-{nombre}.png")
    bpy.ops.render.render(write_still=True)

scene.camera = vistas["comedor"]
scene.render.filepath = "//render/comedor.png"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "comedor.blend"), copy=True)
