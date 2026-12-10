"""Interiores de la granja. Sala, fases 1 (el cuarto), 2 (muebles) y 3 (libros, textiles, adornos y juguetes) y 4 (luz de tarde).
Con "-- prueba" renderiza a media resolución.

Uso, desde esta carpeta (necesita home.blend, que genera home.py):
    blender -b home.blend --python interiores.py

Guarda sala.blend y render/sala4-*.png. No modifica home.blend.
Las medidas del cuarto repiten las del ala en home.py: si cambian allá, cambian aquí.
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
X0, X1 = -8.3, -3.3                # muro de la chimenea y tabique
Y0, Y1 = 2.4, 8.0                  # muro del porche y muro trasero
PISO, TECHO = 0.615, 3.30
FRISO = 1.20                       # altura (absoluta) donde empieza la moldura de media pared
VANO_Y0, VANO_Y1, VANO_Z = 3.7, 6.5, 2.85      # paso hacia la entrada y el comedor
CH_Y, CH_ANCHO, CH_SALE = 5.2, 1.8, 0.30       # chimenea
HOGAR_ANCHO, HOGAR_ALTO = 0.95, 0.80
# huecos de cada muro: (centro, altura inferior, ancho, alto)
VENTANAS = {
    "frente": [(-6.75, 1.30, 0.90, 1.45), (-5.75, 1.30, 0.90, 1.45)],
    "atras": [(-6.5, 1.35, 1.0, 1.35), (-4.0, 1.35, 1.0, 1.35)],
    "chimenea": [(3.30, 1.35, 0.8, 1.35), (7.10, 1.35, 0.8, 1.35)],
}

rnd = random.Random(11)
scene = bpy.context.scene
col = bpy.data.collections.new("sala")
scene.collection.children.link(col)


def material(nombre, color, rugosidad=0.85):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rugosidad
    m.diffuse_color = (*color, 1)
    return m


def restar(objeto, x0, x1, y0, y1, z0, z1):
    c = Lote("cortador", col, bpy.data.materials["mortero"])
    c.caja(x0, x1, y0, y1, z0, z1)
    cortador = c.cerrar()
    mod = objeto.modifiers.new("resta", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cortador
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.meshes.remove(cortador.data)


# ---------------------------------------------------------------- materiales
duelas = [material(f"duela_{i}", c, 0.45) for i, c in
          enumerate(((0.085, 0.037, 0.016), (0.11, 0.05, 0.022), (0.065, 0.028, 0.013)), 1)]
friso = material("friso", (0.55, 0.50, 0.41), 0.6)
papel = material("papel", (0.45, 0.37, 0.26), 0.9)
yeso = material("yeso", (0.52, 0.47, 0.38), 0.95)
moldura = material("moldura", (0.50, 0.45, 0.36), 0.5)
hollin = material("hollin", (0.008, 0.006, 0.005), 1.0)
losa = material("losa_hogar", (0.12, 0.085, 0.065), 0.7)

for i in (1, 2, 3):
    materiales.madera(f"duela_{i}", tuple(c * 0.7 for c in duelas[i - 1].diffuse_color[:3]),
                      tuple(c * 1.35 for c in duelas[i - 1].diffuse_color[:3]),
                      (1.2, 24.0, 24.0), 0.42)
materiales.pintura("friso", 0.02)
materiales.pintura("moldura", 0.01)
materiales.granulado("yeso", 0.8, 35.0, 0.12, relieve=0.15)
materiales.granulado("losa_hogar", 5.0, 40.0, 0.3, relieve=0.4)


def papel_tapiz():
    """Papel con rombos pequeños y manchas de humedad."""
    a = materiales.Arbol("papel")
    sep = a.nodo("ShaderNodeSeparateXYZ")
    a.une(a.pos, sep.inputs[0])

    def calc(op, x, y):
        n = a.nodo("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((x, y)):
            if isinstance(v, float):
                n.inputs[i].default_value = v
            else:
                a.une(v, n.inputs[i])
        return n.outputs[0]

    u = calc("ADD", sep.outputs[0], sep.outputs[1])       # recorre cualquiera de los muros
    dist = None
    for eje in (u, sep.outputs[2]):
        f = calc("ABSOLUTE", calc("SUBTRACT", calc("FRACT", calc("MULTIPLY", eje, 8.0), 0.0), 0.5), 0.0)
        dist = f if dist is None else calc("ADD", dist, f)
    color = a.mezcla(a.rango(dist, 0.13, 0.17, (1.0, 0.0)), a.base, (0.22, 0.16, 0.12))
    manchas = a.ruido((0.8, 0.8, 0.6), 8.0, 0.65)
    color = a.mezcla(a.rango(manchas, 0.50, 0.72), color, (0.24, 0.17, 0.09))
    a.fin(color, 0.9, a.ruido((60.0, 60.0, 60.0), 2.0), 0.15, 0.004)


papel_tapiz()

# ---------------------------------------------------------------- preparar la casa
muros_ala = bpy.data.objects["ala_muros"]
# los vidrios opacos de la sala se quitan para que entre la luz y se vea el campo
for o in [o for o in scene.objects if o.name.startswith(
        ("ala_frente_vidrio", "ala_atras_vidrio", "ala_izquierda_vidrio"))]:
    if o.name != "ala_frente_vidrio_4":
        bpy.data.objects.remove(o)
# boca de la chimenea a través del muro
restar(muros_ala, X0 - 0.2, X0 + 0.05, CH_Y - HOGAR_ANCHO / 2, CH_Y + HOGAR_ANCHO / 2,
       PISO - 0.015, PISO + HOGAR_ALTO)

# ---------------------------------------------------------------- piso y techo
lote = Lote("sala_duela", col, *duelas)
y = Y0
while y < Y1 - 0.001:
    x = X0 - rnd.uniform(0, 1.2)
    ancho = min(0.15, Y1 - y)
    while x < X1:
        largo = rnd.uniform(1.1, 2.4)
        lote.caja(max(x, X0), min(x + largo - 0.004, X1), y, y + ancho - 0.004,
                  PISO - 0.015, PISO, rnd.randrange(3))
        x += largo
    y += 0.15
lote.cerrar()

lote = Lote("sala_techo", col, yeso, moldura)
lote.caja(X0, -0.2, Y0, Y1, TECHO, TECHO + 0.06)
for d, alto in ((0.09, 0.04), (0.055, 0.09), (0.03, 0.13)):          # cornisa escalonada
    lote.caja(X0, X0 + d, Y0, Y1, TECHO - alto, TECHO, 1)
    lote.caja(X1 - d, X1, Y0, Y1, TECHO - alto, TECHO, 1)
    lote.caja(X0, X1, Y0, Y0 + d, TECHO - alto, TECHO, 1)
    lote.caja(X0, X1, Y1 - d, Y1, TECHO - alto, TECHO, 1)
lote.cerrar()

# ---------------------------------------------------------------- tabique con el paso
lote = Lote("sala_tabique", col, friso, moldura)
lote.caja(X1, X1 + 0.12, Y0, VANO_Y0, PISO, TECHO)
lote.caja(X1, X1 + 0.12, VANO_Y1, Y1, PISO, TECHO)
lote.caja(X1, X1 + 0.12, VANO_Y0, VANO_Y1, VANO_Z, TECHO)
for cara in (X1 - 0.025, X1 + 0.12):
    for y0_, y1_ in ((VANO_Y0 - 0.12, VANO_Y0), (VANO_Y1, VANO_Y1 + 0.12)):
        lote.caja(cara, cara + 0.025, y0_, y1_, PISO, VANO_Z, 1)
    lote.caja(cara, cara + 0.025, VANO_Y0 - 0.14, VANO_Y1 + 0.14, VANO_Z, VANO_Z + 0.14, 1)
lote.cerrar()

# ---------------------------------------------------------------- muros: friso, papel y molduras
medio_ch = CH_ANCHO / 2
muros = {
    "frente": (Muro("frente", "x", Y0, 1, None), X0, X1, []),
    "atras": (Muro("atras", "x", Y1, -1, None), X0, X1, []),
    "chimenea": (Muro("chimenea", "y", X0, 1, None), Y0, Y1,
                 [(CH_Y - medio_ch, CH_Y + medio_ch)]),
    "tabique": (Muro("tabique", "y", X1, -1, None), Y0, Y1,
                [(VANO_Y0 - 0.12, VANO_Y1 + 0.12)]),
}
for nombre, (muro, ini, fin, fijos) in muros.items():
    huecos = VENTANAS.get(nombre, [])
    pared = Lote(f"sala_papel_{nombre}", col, papel)
    cortes = sorted({FRISO, TECHO, *(z for _, z0, _, al in huecos for z in (z0, z0 + al))})
    if nombre == "tabique":
        cortes = sorted({*cortes, VANO_Z + 0.14})
    for b0, b1 in zip(cortes, cortes[1:]):
        medio = (b0 + b1) / 2
        tramos = [(ini, fin)]
        if not (nombre == "tabique" and medio > VANO_Z + 0.14):
            for c0, c1 in fijos:
                tramos = quitar(tramos, c0, c1)
        for c, z0, an, al in huecos:
            if z0 < medio < z0 + al:
                tramos = quitar(tramos, c - an / 2, c + an / 2)
        for a0, a1 in tramos:
            muro.pieza(pared, a0, a1, b0, b1, 0, 0.004)
    pared.cerrar()

    tablas = Lote(f"sala_friso_{nombre}", col, friso, moldura)
    a = ini
    while a < fin - 0.001:
        tramos = [(a, min(a + 0.134, fin))]
        for c0, c1 in fijos:
            tramos = quitar(tramos, c0, c1)
        for a0, a1 in tramos:
            if a1 - a0 > 0.02:
                muro.pieza(tablas, a0, a1, PISO, FRISO, 0, 0.014)
        a += 0.14
    tramos = [(ini, fin)]
    for c0, c1 in fijos:
        tramos = quitar(tramos, c0, c1)
    for a0, a1 in tramos:
        muro.pieza(tablas, a0, a1, PISO, PISO + 0.13, 0, 0.030, 1)          # zoclo
        muro.pieza(tablas, a0, a1, FRISO, FRISO + 0.035, 0, 0.026, 1)       # moldura
        muro.pieza(tablas, a0, a1, FRISO + 0.035, FRISO + 0.06, 0, 0.045, 1)
    tablas.cerrar()

    marco = Lote(f"sala_marcos_{nombre}", col, moldura)
    for c, z0, an, al in huecos:
        a0, a1, z1 = c - an / 2, c + an / 2, z0 + al
        muro.pieza(marco, a0 - 0.09, a0, z0, z1, 0, 0.03)
        muro.pieza(marco, a1, a1 + 0.09, z0, z1, 0, 0.03)
        muro.pieza(marco, a0 - 0.11, a1 + 0.11, z1, z1 + 0.11, 0, 0.038)
        muro.pieza(marco, a0 - 0.13, a1 + 0.13, z1 + 0.11, z1 + 0.135, 0, 0.065)
        muro.pieza(marco, a0 - 0.12, a1 + 0.12, z0 - 0.035, z0, -0.03, 0.09)     # repisa
        muro.pieza(marco, a0 - 0.09, a1 + 0.09, z0 - 0.095, z0 - 0.035, 0, 0.03)
    marco.cerrar()

# ---------------------------------------------------------------- entrada (solo acabados, se ve por el paso)
EX0, EX1 = X1 + 0.12, -0.2
lote = Lote("entrada_duela", col, *duelas)
y = Y0
while y < Y1 - 0.001:
    x = EX0 - rnd.uniform(0, 1.2)
    ancho = min(0.15, Y1 - y)
    while x < EX1:
        largo = rnd.uniform(1.1, 2.4)
        lote.caja(max(x, EX0), min(x + largo - 0.004, EX1), y, y + ancho - 0.004,
                  PISO - 0.015, PISO, rnd.randrange(3))
        x += largo
    y += 0.15
lote.cerrar()
for nombre, muro, ini, fin, huecos in (
        ("frente", Muro("ent_frente", "x", Y0, 1, None), EX0, EX1,
         [(-2.30, PISO, 0.95, 2.085), (-0.95, 1.30, 0.90, 1.45)]),
        ("atras", Muro("ent_atras", "x", Y1, -1, None), EX0, EX1, [(-1.6, 1.35, 1.0, 1.35)]),
        ("fondo", Muro("ent_fondo", "y", EX1, -1, None), Y0, Y1, [])):
    pared = Lote(f"entrada_muro_{nombre}", col, papel, friso, moldura)
    cortes = sorted({PISO, FRISO, TECHO, *(z for _, z0, _, al in huecos for z in (z0, z0 + al))})
    for b0, b1 in zip(cortes, cortes[1:]):
        medio = (b0 + b1) / 2
        tramos = [(ini, fin)]
        for c, z0, an, al in huecos:
            if z0 < medio < z0 + al:
                tramos = quitar(tramos, c - an / 2, c + an / 2)
        for a0, a1 in tramos:
            if medio > FRISO:
                muro.pieza(pared, a0, a1, b0, b1, 0, 0.004)
                continue
            a = a0
            while a < a1 - 0.02:
                muro.pieza(pared, a, min(a + 0.134, a1), b0, b1, 0, 0.014, 1)
                a += 0.14
    tramos = [(ini, fin)]
    for c, z0, an, al in huecos:
        if z0 <= PISO:
            tramos = quitar(tramos, c - an / 2 - 0.09, c + an / 2 + 0.09)
    for a0, a1 in tramos:
        muro.pieza(pared, a0, a1, PISO, PISO + 0.13, 0, 0.030, 2)
        muro.pieza(pared, a0, a1, FRISO, FRISO + 0.05, 0, 0.032, 2)
    for c, z0, an, al in huecos:
        a0, a1, z1 = c - an / 2, c + an / 2, z0 + al
        muro.pieza(pared, a0 - 0.09, a0, z0, z1, 0, 0.034, 2)
        muro.pieza(pared, a1, a1 + 0.09, z0, z1, 0, 0.034, 2)
        muro.pieza(pared, a0 - 0.11, a1 + 0.11, z1, z1 + 0.11, 0, 0.04, 2)
    pared.cerrar()

luz_e = bpy.data.lights.new("luz_entrada", "AREA")
luz_e.size, luz_e.energy, luz_e.color = 1.4, 9.0, (1.0, 0.82, 0.62)
o = bpy.data.objects.new("luz_entrada", luz_e)
o.location = ((EX0 + EX1) / 2, CH_Y, TECHO - 0.1)
o.visible_camera = False
col.objects.link(o)

# ---------------------------------------------------------------- chimenea
x_f = X0 + CH_SALE
h_y0, h_y1 = CH_Y - HOGAR_ANCHO / 2, CH_Y + HOGAR_ANCHO / 2
lote = Lote("sala_chimenea", col, bpy.data.materials["mortero"], hollin, losa)
lote.caja(X0, x_f, CH_Y - medio_ch, h_y0, PISO, TECHO)
lote.caja(X0, x_f, h_y1, CH_Y + medio_ch, PISO, TECHO)
lote.caja(X0, x_f, h_y0, h_y1, PISO + HOGAR_ALTO, TECHO)
lote.caja(X0 - 0.2, X0 - 0.17, h_y0, h_y1, PISO, PISO + HOGAR_ALTO, 1)           # fondo
for y_ in (h_y0, h_y1 - 0.012):                                                  # costados
    lote.caja(X0 - 0.17, x_f - 0.02, y_, y_ + 0.012, PISO, PISO + HOGAR_ALTO, 1)
lote.caja(X0 - 0.2, x_f, h_y0, h_y1, PISO - 0.015, PISO + 0.005, 1)
lote.caja(x_f, x_f + 0.42, CH_Y - medio_ch, CH_Y + medio_ch, PISO, PISO + 0.035, 2)   # losa
lote.cerrar()

lote = Lote("sala_ladrillos", col, *(bpy.data.materials[f"ladrillo_{i}"] for i in (1, 2, 3)))
frente = Muro("ch", "y", x_f, 1, None)
z, fila = PISO + 0.035, 0
while z < TECHO - 0.14:
    z1 = z + 0.075
    a = CH_Y - medio_ch - 0.115 * (fila % 2)
    while a < CH_Y + medio_ch:
        tramos = [(max(a, CH_Y - medio_ch), min(a + 0.218, CH_Y + medio_ch))]
        if z < PISO + HOGAR_ALTO:
            tramos = quitar(tramos, h_y0, h_y1)
        for a0, a1 in tramos:
            if a1 - a0 > 0.02:
                frente.pieza(lote, a0, a1, z, z1 - 0.012, 0, rnd.uniform(0.008, 0.016),
                             rnd.randrange(3))
        a += 0.23
    for signo in (-1, 1):                      # costados de la chimenea
        lado = Muro("ch_lado", "x", CH_Y + signo * medio_ch, signo, None)
        x = X0 - 0.115 * (fila % 2)
        while x < x_f:
            a0, a1 = max(x, X0), min(x + 0.218, x_f)
            if a1 - a0 > 0.02:
                lado.pieza(lote, a0, a1, z, z1 - 0.012, 0, rnd.uniform(0.008, 0.016),
                           rnd.randrange(3))
            x += 0.23
    z = z1
    fila += 1
lote.cerrar()

# ---------------------------------------------------------------- muebles (fase 2)
laca = material("laca_blanca", (0.60, 0.56, 0.47), 0.35)
nogal = material("nogal", (0.065, 0.028, 0.012), 0.42)
tela = material("tela_verde", (0.026, 0.060, 0.030), 0.95)
bronce = material("bronce", (0.055, 0.036, 0.018), 0.35)
bronce.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
opalina = material("opalina", (0.55, 0.50, 0.40), 0.25)
t_orilla = material("tapete_orilla", (0.085, 0.016, 0.012), 0.97)
t_crema = material("tapete_crema", (0.30, 0.21, 0.12), 0.97)
t_campo = material("tapete_campo", (0.018, 0.026, 0.042), 0.97)
materiales.madera("nogal", (0.030, 0.012, 0.005), (0.11, 0.048, 0.019), (18.0, 18.0, 2.0), 0.38)
materiales.pintura("laca_blanca", 0.008)
materiales.granulado("tela_verde", 6.0, 260.0, 0.22, relieve=0.5, rugosidad=0.95)
for nombre in ("tapete_orilla", "tapete_crema", "tapete_campo"):
    materiales.granulado(nombre, 3.0, 220.0, 0.28, relieve=0.7, rugosidad=0.98)


def torno(nombre, centro, perfil, mat, lados=32):
    """Sólido de revolución alrededor del eje Z. perfil = [(radio, altura relativa)]."""
    v, f = [], []
    for r, z in perfil:
        for k in range(lados):
            a = 2 * math.pi * k / lados
            v.append((centro[0] + r * math.cos(a), centro[1] + r * math.sin(a), centro[2] + z))
    for i in range(len(perfil) - 1):
        for k in range(lados):
            p = i * lados
            f.append((p + k, p + (k + 1) % lados, p + lados + (k + 1) % lados, p + lados + k))
    return pieza(nombre, v, f, mat)


def pieza(nombre, v, f, mat, suave=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [suave] * len(me.polygons))
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    return o


def cojin(nombre, centro, medidas, mat, redondez=0.28, giro=(0, 0, 0)):
    """Caja de esquinas suaves y caras abombadas (superelipsoide)."""
    nu, nv = 48, 28
    ax, ay, az = (m / 2 for m in medidas)

    def pot(c, e):
        return math.copysign(abs(c) ** e, c)

    v, f = [], []
    for j in range(nv + 1):
        fi = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            th = 2 * math.pi * i / nu
            v.append((ax * pot(math.cos(fi), redondez) * pot(math.cos(th), redondez),
                      ay * pot(math.cos(fi), redondez) * pot(math.sin(th), redondez),
                      az * pot(math.sin(fi), redondez)))
    for j in range(nv):
        for i in range(nu):
            p, q = j * nu, (j + 1) * nu
            f.append((p + i, p + (i + 1) % nu, q + (i + 1) % nu, q + i))
    o = pieza(nombre, v, f, mat)
    o.location, o.rotation_euler = centro, giro
    return o


# ---- repisa de la chimenea
lote = Lote("repisa", col, laca)
for s in (-1, 1):
    y_ = CH_Y + s * 0.71
    lote.caja(x_f, x_f + 0.075, y_ - 0.11, y_ + 0.11, PISO + 0.035, PISO + 0.20)     # basa
    lote.caja(x_f, x_f + 0.050, y_ - 0.09, y_ + 0.09, PISO + 0.20, PISO + 0.93)      # pilastra
    for d in (-0.045, 0.0, 0.045):                                                    # estrías
        lote.caja(x_f + 0.05, x_f + 0.062, y_ + d - 0.012, y_ + d + 0.012,
                  PISO + 0.26, PISO + 0.87)
    lote.caja(x_f, x_f + 0.072, y_ - 0.11, y_ + 0.11, PISO + 0.93, PISO + 1.00)
lote.caja(x_f, x_f + 0.058, CH_Y - 0.82, CH_Y + 0.82, PISO + 1.00, PISO + 1.17)       # friso
lote.caja(x_f + 0.058, x_f + 0.070, CH_Y - 0.50, CH_Y + 0.50, PISO + 1.035, PISO + 1.135)
for d, z0_, z1_ in ((0.09, 1.17, 1.20), (0.13, 1.20, 1.23), (0.24, 1.23, 1.29)):      # repisa
    ancho = 0.82 + d * 0.5
    lote.caja(x_f, x_f + d, CH_Y - ancho, CH_Y + ancho, PISO + z0_, PISO + z1_)
lote.cerrar()
lote = Lote("morillos", col, bronce)                                                  # parrilla del hogar
for y_ in (-0.26, 0.26):
    lote.caja(X0 - 0.05, x_f - 0.03, CH_Y + y_ - 0.015, CH_Y + y_ + 0.015, PISO + 0.09, PISO + 0.12)
    lote.caja(x_f - 0.05, x_f - 0.02, CH_Y + y_ - 0.018, CH_Y + y_ + 0.018, PISO, PISO + 0.30)
for k in range(6):
    xk = X0 - 0.03 + k * 0.045
    lote.caja(xk, xk + 0.018, CH_Y - 0.28, CH_Y + 0.28, PISO + 0.12, PISO + 0.135)
lote.cerrar()


# ---- libreros, entre la chimenea y cada ventana
def librero(nombre, y0_, y1_):
    lote = Lote(nombre, col, nogal)
    xa, xb, alto = X0 + 0.03, X0 + 0.34, 2.05
    for ya in (y0_, y1_ - 0.028):
        lote.caja(xa, xb, ya, ya + 0.028, PISO, PISO + alto)
    lote.caja(xa, xa + 0.015, y0_, y1_, PISO, PISO + alto)                            # fondo
    lote.caja(xa, xb + 0.012, y0_, y1_, PISO, PISO + 0.11)
    for z_ in (0.52, 0.92, 1.30, 1.66):
        lote.caja(xa, xb, y0_ + 0.028, y1_ - 0.028, PISO + z_, PISO + z_ + 0.028)
    lote.caja(xa, xb, y0_, y1_, PISO + alto - 0.05, PISO + alto)
    lote.caja(xa, xb + 0.03, y0_ - 0.012, y1_ + 0.012, PISO + alto, PISO + alto + 0.045)
    lote.cerrar()


librero("librero_izq", 3.835, 4.29)
librero("librero_der", 6.11, 6.565)

# ---- sofá contra el muro del porche, mirando al centro
SX, SY = -5.75, Y0 + 0.56
cojin("sofa_base", (SX, SY, PISO + 0.27), (2.20, 0.92, 0.26), tela, 0.18)
cojin("sofa_respaldo", (SX, SY - 0.37, PISO + 0.57), (2.20, 0.24, 0.70), tela, 0.25)
for s in (-1, 1):
    cojin("sofa_brazo", (SX + s * 1.03, SY + 0.01, PISO + 0.46), (0.28, 0.94, 0.44), tela, 0.35)
for i in (-1, 0, 1):
    cojin("sofa_asiento", (SX + i * 0.59, SY + 0.09, PISO + 0.465), (0.60, 0.72, 0.19), tela, 0.33)
    cojin("sofa_cojin", (SX + i * 0.59, SY - 0.20, PISO + 0.74), (0.585, 0.22, 0.44), tela, 0.42,
          (math.radians(11), 0, 0))
for dx in (-1.0, 1.0):
    for dy in (-0.36, 0.38):
        torno("sofa_pata", (SX + dx, SY + dy, PISO), [(0.0, 0.0), (0.026, 0.0), (0.042, 0.14),
                                                    (0.0, 0.14)], nogal, 16)

# ---- tapete
TX0, TX1, TY0, TY1 = -7.55, -4.45, 3.75, 6.65
cx, cy = (TX0 + TX1) / 2, (TY0 + TY1) / 2
capas = Lote("tapete", col, t_orilla, t_crema, t_campo)
for margen, mat_i, z_ in ((0.0, 0, 0.008), (0.17, 1, 0.009), (0.21, 0, 0.010),
                          (0.34, 1, 0.011), (0.37, 2, 0.012)):
    capas.caja(TX0 + margen, TX1 - margen, TY0 + margen, TY1 - margen, PISO, PISO + z_, mat_i)


def rombo(x, y, rx, ry, z_, mat_i):
    capas.hexa([(x - rx, y, PISO), (x, y - ry, PISO), (x + rx, y, PISO), (x, y + ry, PISO),
                (x - rx, y, PISO + z_), (x, y - ry, PISO + z_), (x + rx, y, PISO + z_),
                (x, y + ry, PISO + z_)], mat_i)


for k, (r, mat_i) in enumerate(((0.62, 1), (0.54, 0), (0.36, 1), (0.30, 2), (0.15, 0), (0.07, 1))):
    rombo(cx, cy, r, r * 0.86, 0.013 + k * 0.0006, mat_i)
for sx in (-1, 1):
    for sy in (-1, 1):
        for r, mat_i, z_ in ((0.22, 1, 0.014), (0.16, 0, 0.0146), (0.07, 1, 0.0152)):
            rombo(cx + sx * 0.78, cy + sy * 0.72, r, r, z_, mat_i)
for k in range(15):                                              # grecas de la orilla
    t = (k + 0.5) / 15
    for x, y in ((TX0 + 0.27 + t * (TX1 - TX0 - 0.54), TY0 + 0.275),
                 (TX0 + 0.27 + t * (TX1 - TX0 - 0.54), TY1 - 0.275),
                 (TX0 + 0.275, TY0 + 0.27 + t * (TY1 - TY0 - 0.54)),
                 (TX1 - 0.275, TY0 + 0.27 + t * (TY1 - TY0 - 0.54))):
        rombo(x, y, 0.055, 0.055, 0.0125, 1)
y = TY0 + 0.01
while y < TY1 - 0.01:                                            # flecos
    for x in (TX0, TX1):
        largo = rnd.uniform(0.06, 0.09) * (1 if x == TX1 else -1)
        capas.caja(min(x, x + largo), max(x, x + largo), y, y + 0.008, PISO, PISO + 0.005, 1)
    y += 0.022
capas.cerrar()

# ---- ventilador de techo
VX, VY = (X0 + X1) / 2, CH_Y
torno("vent_roseta", (VX, VY, TECHO), [(0.0, 0), (0.095, 0), (0.085, -0.035), (0.03, -0.06),
                                      (0.016, -0.06), (0.016, -0.17), (0.0, -0.17)], bronce)
torno("vent_motor", (VX, VY, TECHO - 0.17), [(0.0, 0.01), (0.07, 0.0), (0.15, -0.035),
                                             (0.155, -0.10), (0.09, -0.14), (0.05, -0.15),
                                             (0.05, -0.20), (0.085, -0.22), (0.06, -0.26),
                                             (0.0, -0.27)], bronce)
for k in range(5):
    a = 2 * math.pi * k / 5 + 0.3
    u, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    z_ = TECHO - 0.275
    v = []
    for dz in (0.0, 0.009):
        for r, medio in ((0.26, 0.055), (0.36, 0.075), (0.74, 0.088), (0.80, 0.066)):
            for s in (-1, 1):
                p = Vector((VX, VY, z_ + dz + s * medio * 0.16)) + u * r + w * (s * medio)
                v.append(tuple(p))
    f = []
    for i in range(3):
        f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        f.append((8 + 2 * i, 8 + 2 * i + 2, 8 + 2 * i + 3, 8 + 2 * i + 1))
        f.append((2 * i, 2 * i + 2, 8 + 2 * i + 2, 8 + 2 * i))
        f.append((2 * i + 1, 8 + 2 * i + 1, 8 + 2 * i + 3, 2 * i + 3))
    f.extend(((0, 8, 9, 1), (6, 7, 15, 14)))
    pieza("vent_aspa", v, f, nogal, False)
    brazo = [Vector((VX, VY, z_ + 0.012)) + u * r + w * (s * 0.022) + Vector((0, 0, dz))
             for dz in (0, 0.008) for r, s in ((0.10, -1), (0.33, -1), (0.33, 1), (0.10, 1))]
    pieza("vent_brazo", [tuple(p) for p in brazo],
          [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
          bronce, False)
for k in range(3):
    a = 2 * math.pi * k / 3
    torno("vent_tulipa", (VX + 0.105 * math.cos(a), VY + 0.105 * math.sin(a), TECHO - 0.44),
          [(0.0, 0.07), (0.022, 0.065), (0.035, 0.04), (0.052, 0.0), (0.062, -0.045),
           (0.055, -0.047), (0.044, 0.0), (0.0, 0.05)], opalina, 24)

# ---------------------------------------------------------------- detalles (fase 3)
def plano(nombre, color, rugosidad=0.8, grano=None):
    m = material(nombre, color, rugosidad)
    if grano:
        materiales.granulado(nombre, grano[0], grano[1], 0.22, relieve=0.4, rugosidad=rugosidad)
    return m


def tubo(nombre, puntos, radio, mat):
    cu = bpy.data.curves.new(nombre, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radio, 4, True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(puntos) - 1)
    for bp, p in zip(sp.bezier_points, puntos):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.materials.append(mat)
    o = bpy.data.objects.new(nombre, cu)
    col.objects.link(o)
    return o


# ---- libros
lomos = [plano(f"libro_{i}", c, 0.65, (9.0, 150.0)) for i, c in enumerate((
    (0.16, 0.022, 0.016), (0.022, 0.05, 0.085), (0.025, 0.065, 0.035), (0.25, 0.14, 0.03),
    (0.07, 0.04, 0.025), (0.35, 0.29, 0.19), (0.03, 0.028, 0.03)))]
papelb = plano("hojas", (0.55, 0.48, 0.34), 0.9)
libros = Lote("libros", col, *lomos, papelb)


def libro(x, y, z, fondo, grueso, alto, color, incline=0.0):
    """Libro de pie, con el lomo hacia la sala (+X). `incline` desplaza su parte alta en Y."""
    def caja(x0, x1, y0, y1, z0, z1, mat):
        d0, d1 = incline * (z0 - z) / alto, incline * (z1 - z) / alto
        libros.hexa([(x0, y0 + d0, z0), (x1, y0 + d0, z0), (x1, y1 + d0, z0), (x0, y1 + d0, z0),
                     (x0, y0 + d1, z1), (x1, y0 + d1, z1), (x1, y1 + d1, z1), (x0, y1 + d1, z1)], mat)

    caja(x, x + fondo, y, y + 0.004, z, z + alto, color)
    caja(x, x + fondo, y + grueso - 0.004, y + grueso, z, z + alto, color)
    caja(x + fondo - 0.006, x + fondo, y + 0.004, y + grueso - 0.004, z, z + alto, color)
    caja(x, x + fondo - 0.006, y + 0.004, y + grueso - 0.004, z + 0.004, z + alto - 0.006, len(lomos))


def pila(x, y, z, n, ancho=0.20):
    for _ in range(n):
        g = rnd.uniform(0.025, 0.045)
        dx, dy, c = rnd.uniform(-0.012, 0.012), rnd.uniform(-0.012, 0.012), rnd.randrange(len(lomos))
        libros.caja(x + dx, x + 0.17 + dx, y + dy, y + ancho + dy, z, z + 0.005, c)
        libros.caja(x + dx, x + 0.164 + dx, y + 0.006 + dy, y + ancho - 0.006 + dy,
                    z + 0.005, z + g - 0.005, len(lomos))
        libros.caja(x + dx, x + 0.17 + dx, y + dy, y + ancho + dy, z + g - 0.005, z + g, c)
        z += g


for y0_, y1_ in ((3.835, 4.29), (6.11, 6.565)):
    for nivel, z_ in enumerate((0.11, 0.548, 0.948, 1.328, 1.688)):
        z_ += PISO
        ya, yb = y0_ + 0.035, y1_ - 0.035
        if (nivel + int(y0_)) % 3 == 0:
            pila(X0 + 0.09, ya + 0.04, z_, rnd.randint(3, 5))
            continue
        y_ = ya
        while y_ < yb - 0.045:
            g = rnd.uniform(0.022, 0.048)
            alto = rnd.uniform(0.19, 0.30)
            libro(X0 + 0.07 + rnd.uniform(0, 0.03), y_, z_, rnd.uniform(0.15, 0.20), g, alto,
                  rnd.randrange(len(lomos)))
            y_ += g + 0.002
            if rnd.random() < 0.10 and y_ < yb - 0.12:
                libro(X0 + 0.08, y_ + 0.07, z_, 0.17, 0.028, 0.22, rnd.randrange(len(lomos)), -0.07)
                break
pila(-4.45, Y0 + 0.06, PISO, 7, 0.24)
libros.cerrar()

# ---- cuadro en el muro trasero, entre las dos ventanas
marco_c = plano("marco_cuadro", (0.12, 0.065, 0.022), 0.35)
oleo = [plano(f"oleo_{i}", c, 0.7, (7.0, 90.0)) for i, c in enumerate((
    (0.52, 0.30, 0.17), (0.12, 0.11, 0.17), (0.55, 0.50, 0.48), (0.020, 0.050, 0.030),
    (0.28, 0.17, 0.04)))]
muro_atras = muros["atras"][0]
cuadro = Lote("cuadro", col, marco_c, *oleo)
ca0, ca1, cz0, cz1 = -5.75, -4.75, 1.80, 2.50
muro_atras.pieza(cuadro, ca0, ca1, cz0, cz1, 0.004, 0.012, 1)
for a0, a1, z0_, z1_ in ((ca0 - 0.07, ca0, cz0 - 0.07, cz1 + 0.07), (ca1, ca1 + 0.07, cz0 - 0.07, cz1 + 0.07),
                         (ca0, ca1, cz0 - 0.07, cz0), (ca0, ca1, cz1, cz1 + 0.07)):
    muro_atras.pieza(cuadro, a0, a1, z0_, z1_, 0, 0.045, 0)


def silueta(puntos, d, mat):
    """Franja pintada desde el borde inferior del cuadro hasta los puntos (u 0..1, v 0..1)."""
    for (u0, v0), (u1, v1) in zip(puntos, puntos[1:]):
        a0, a1 = ca0 + u0 * (ca1 - ca0), ca0 + u1 * (ca1 - ca0)
        z_0, z_1 = cz0 + v0 * (cz1 - cz0), cz0 + v1 * (cz1 - cz0)
        P = muro_atras.punto
        cuadro.hexa([P(a0, cz0, 0.012), P(a1, cz0, 0.012), P(a1, cz0, d), P(a0, cz0, d),
                     P(a0, z_0, 0.012), P(a1, z_1, 0.012), P(a1, z_1, d), P(a0, z_0, d)], mat)


silueta([(0, 0.45), (0.2, 0.75), (0.33, 0.58), (0.55, 0.86), (0.75, 0.55), (0.88, 0.66), (1, 0.5)], 0.013, 2)
silueta([(0.14, 0.50), (0.2, 0.75), (0.27, 0.62), (0.33, 0.50)], 0.0135, 3)
silueta([(0.46, 0.55), (0.55, 0.86), (0.64, 0.66), (0.70, 0.50)], 0.0135, 3)
silueta([(0, 0.40)] + [((i + 1) / 24, 0.30 + (0.16 if i % 2 else 0.02) + rnd.uniform(0, 0.05))
                       for i in range(23)] + [(1, 0.36)], 0.014, 4)
silueta([(0, 0.26), (0.3, 0.31), (0.65, 0.22), (1, 0.28)], 0.015, 5)
cuadro.cerrar()

# ---- corona sobre la repisa
rama_seca = plano("rama_seca", (0.07, 0.04, 0.02), 0.9)
hojas_c = [plano(f"hoja_{i}", c, 0.85) for i, c in enumerate((
    (0.045, 0.075, 0.025), (0.11, 0.12, 0.04), (0.17, 0.11, 0.03)))]
baya = plano("baya", (0.22, 0.015, 0.012), 0.35)
cy_, cz_, R = CH_Y, PISO + 1.88, 0.27
for fase_ in (0.0, 2.1, 4.2):
    tubo("corona_vara", [(x_f + 0.04 + 0.012 * math.sin(3 * a + fase_),
                          cy_ + (R + 0.025 * math.sin(5 * a + fase_)) * math.cos(a),
                          cz_ + (R + 0.025 * math.sin(5 * a + fase_)) * math.sin(a))
                         for a in (2 * math.pi * k / 24 for k in range(25))], 0.008, rama_seca)
corona = Lote("corona_hojas", col, *hojas_c, baya)
for k in range(520):
    a = rnd.uniform(0, 2 * math.pi)
    r = R + rnd.gauss(0, 0.035)
    p = Vector((x_f + 0.05 + rnd.uniform(-0.02, 0.035), cy_ + r * math.cos(a), cz_ + r * math.sin(a)))
    rumbo = Vector((rnd.uniform(-0.2, 0.4), -math.sin(a) + rnd.uniform(-0.6, 0.6),
                    math.cos(a) + rnd.uniform(-0.6, 0.6))).normalized()
    ancho = rumbo.orthogonal().normalized() * rnd.uniform(0.010, 0.018)
    q = [p, p + rumbo * 0.03 + ancho, p + rumbo * 0.065, p + rumbo * 0.03 - ancho]
    corona.hexa([tuple(v) for v in q] + [tuple(v + Vector((0.003, 0, 0))) for v in q],
                rnd.choice((0, 0, 1, 2)))
    if k % 17 == 0:
        corona.caja(p.x + 0.015, p.x + 0.033, p.y - 0.009, p.y + 0.009, p.z - 0.009, p.z + 0.009, 3)
corona.cerrar()

# ---- adornos sobre la repisa
cera = plano("cera", (0.60, 0.52, 0.36), 0.4)
z_r = PISO + 1.29
for y_, alto in ((CH_Y - 0.72, 0.19), (CH_Y - 0.58, 0.13)):
    torno("candelero", (x_f + 0.12, y_, z_r), [(0.0, 0), (0.045, 0), (0.02, 0.02), (0.012, 0.07),
                                               (0.026, 0.085), (0.0, 0.085)], bronce, 20)
    torno("vela", (x_f + 0.12, y_, z_r + 0.085), [(0.0, 0), (0.017, 0), (0.017, alto), (0.0, alto + 0.004)],
          cera, 16)
torno("florero", (x_f + 0.12, CH_Y + 0.68, z_r), [(0.0, 0), (0.045, 0), (0.07, 0.06), (0.055, 0.13),
                                                 (0.028, 0.17), (0.036, 0.20), (0.0, 0.19)], opalina)
for k in range(7):
    a = rnd.uniform(0, 6.28)
    tubo("flor_seca", [(x_f + 0.12, CH_Y + 0.68, z_r + 0.17),
                       (x_f + 0.12 + 0.05 * math.cos(a), CH_Y + 0.68 + 0.07 * math.sin(a),
                        z_r + rnd.uniform(0.30, 0.42))], 0.0025, rama_seca)

# ---- cortinas y cortineros
gasa = plano("gasa", (0.72, 0.68, 0.58), 0.9)
t_ = gasa.node_tree
trans = t_.nodes.new("ShaderNodeBsdfTranslucent")
trans.inputs["Color"].default_value = (0.85, 0.74, 0.55, 1)
mix_ = t_.nodes.new("ShaderNodeMixShader")
mix_.inputs[0].default_value = 0.5
t_.links.new(t_.nodes["Principled BSDF"].outputs[0], mix_.inputs[1])
t_.links.new(trans.outputs[0], mix_.inputs[2])
t_.links.new(mix_.outputs[0], t_.nodes["Material Output"].inputs["Surface"])

for nombre, huecos in VENTANAS.items():
    muro = muros[nombre][0]
    for c, z0, an, al in huecos:
        arriba, abajo = z0 + al + 0.17, z0 - 0.16
        # las ventanas dobles del porche comparten cortinero: solo se cuelga el lado de afuera
        lados = (-1, 1) if nombre != "frente" else ((-1,) if c == -6.75 else (1,))
        for s in lados:
            nu, nv = 56, 48
            v, f = [], []
            for j in range(nv + 1):
                tz = j / nv                                   # 0 abajo, 1 arriba
                z = abajo + (arriba - abajo) * tz
                amarre = math.exp(-((tz - 0.40) / 0.16) ** 2)
                abre = (0.30 + 0.55 * max(0.0, tz - 0.40) ** 1.2) * (an if nombre != "frente" else an * 1.1)
                abre = max(0.12, abre * (1 - 0.55 * amarre))
                borde = c + s * (an / 2 + 0.11)
                for i in range(nu + 1):
                    u = i / nu                                # 0 orilla de afuera
                    a = borde - s * u * abre
                    d = 0.095 + 0.022 * math.sin(u * 2 * math.pi * 6 + 0.6 * math.sin(tz * 5)) * \
                        (1 - 0.4 * amarre) + 0.006 * math.sin(tz * 23 + u * 9)
                    v.append(muro.punto(a, z, d))
            for j in range(nv):
                for i in range(nu):
                    p = j * (nu + 1) + i
                    f.append((p, p + 1, p + nu + 2, p + nu + 1))
            pieza("cortina", v, f, gasa)
            za = abajo + (arriba - abajo) * 0.40
            ancho_amarre = max(0.12, 0.45 * (0.30 * an))
            borde = c + s * (an / 2 + 0.11)
            tubo("amarre", [muro.punto(borde + s * 0.01, za, 0.09),
                            muro.punto(borde - s * ancho_amarre * 0.6, za - 0.03, 0.135),
                            muro.punto(borde - s * (ancho_amarre + 0.02), za, 0.09)], 0.012, t_crema)
    if nombre == "frente":
        tramos_r = [(huecos[0][0] - huecos[0][2] / 2 - 0.17, huecos[1][0] + huecos[1][2] / 2 + 0.17)]
    else:
        tramos_r = [(c - an / 2 - 0.15, c + an / 2 + 0.15) for c, _, an, _ in huecos]
    z_c = huecos[0][1] + huecos[0][3] + 0.18
    for a0, a1 in tramos_r:
        tubo("cortinero", [muro.punto(a0, z_c, 0.10), muro.punto((a0 + a1) / 2, z_c, 0.10),
                           muro.punto(a1, z_c, 0.10)], 0.012, bronce)
        for a in (a0, a1):
            cojin("remate_cortinero", muro.punto(a, z_c, 0.10), (0.045, 0.045, 0.045), bronce, 1.0)

# ---- manta sobre el respaldo y cojines sueltos
lana = plano("lana_mostaza", (0.30, 0.15, 0.022), 0.98, (12.0, 190.0))
ruta = [(-0.53, 0.50), (-0.52, 0.93), (-0.36, 1.015), (-0.17, 1.00), (-0.07, 0.86), (-0.03, 0.66),
        (0.06, 0.585), (0.26, 0.578), (0.44, 0.572), (0.52, 0.50), (0.53, 0.27)]


def suave(p0, p1, p2, p3, t):
    return tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t +
                        (3 * b - 3 * c + d - a) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3))


camino_m = []
for i in range(len(ruta) - 1):
    quad = [ruta[max(0, i - 1)], ruta[i], ruta[i + 1], ruta[min(len(ruta) - 1, i + 2)]]
    camino_m.extend(suave(*quad, k / 8) for k in range(8))
camino_m.append(ruta[-1])
nu = 40
v, f = [], []
for j, (dy, z) in enumerate(camino_m):
    s_ = j / (len(camino_m) - 1)
    for i in range(nu + 1):
        u = i / nu
        ancho = 0.66 * (1 - 0.10 * math.sin(s_ * 5.0))
        pliegue = 0.016 * math.sin(u * 19 + s_ * 7) + 0.010 * math.sin(u * 43 - s_ * 13)
        v.append((SX - 0.62 + (u - 0.5) * ancho + 0.12 * (s_ - 0.5), SY + dy + pliegue * 0.5,
                  PISO + z + 0.012 + abs(pliegue)))
for j in range(len(camino_m) - 1):
    for i in range(nu):
        p = j * (nu + 1) + i
        f.append((p, p + 1, p + nu + 2, p + nu + 1))
manta = pieza("manta", v, f, lana)
manta.modifiers.new("grosor", "SOLIDIFY").thickness = 0.014

bordado = plano("cojin_crudo", (0.42, 0.33, 0.20), 0.97, (8.0, 200.0))
ocre = plano("cojin_ocre", (0.28, 0.075, 0.030), 0.97, (8.0, 200.0))
cojin("cojin_suelto", (SX + 0.76, SY - 0.03, PISO + 0.76), (0.44, 0.15, 0.42), bordado, 0.55,
      (math.radians(16), math.radians(6), math.radians(14)))
cojin("cojin_suelto", (SX + 0.34, SY - 0.05, PISO + 0.72), (0.36, 0.13, 0.34), ocre, 0.55,
      (math.radians(18), math.radians(-9), math.radians(-6)))

# ---- mesita y globo terráqueo
MX, MY = -7.45, 2.90
torno("mesita", (MX, MY, PISO), [(0.0, 0), (0.16, 0), (0.15, 0.025), (0.035, 0.05), (0.028, 0.30),
                                 (0.05, 0.36), (0.03, 0.54), (0.29, 0.56), (0.29, 0.59), (0.0, 0.59)], nogal)
z_g = PISO + 0.59
torno("globo_pie", (MX, MY, z_g), [(0.0, 0), (0.09, 0), (0.08, 0.02), (0.015, 0.035), (0.015, 0.06),
                                   (0.0, 0.06)], nogal, 24)
mar = plano("globo", (0.035, 0.12, 0.17), 0.35)
a_ = materiales.Arbol("globo")
tierra_ = a_.rango(a_.ruido((11.0, 11.0, 11.0), 8.0, 0.62), 0.50, 0.515)
a_.fin(a_.mezcla(tierra_, a_.base, (0.34, 0.24, 0.09)), 0.35)
centro_g = (MX, MY, z_g + 0.25)
torno("globo_bola", centro_g, [(0.17 * math.cos(a), 0.17 * math.sin(a))
                               for a in (math.pi * (k / 32 - 0.5) for k in range(33))], mar, 48)
tubo("globo_meridiano", [(MX - 0.19 * math.cos(a) * 0.5, MY - 0.19 * math.cos(a) * 0.87,
                          centro_g[2] + 0.19 * math.sin(a))
                         for a in (math.pi * (k / 12 - 0.5) for k in range(13))], 0.007, bronce)

# ---- juguetes
juguete = [plano(f"juguete_{i}", c, 0.45) for i, c in enumerate((
    (0.38, 0.035, 0.025), (0.03, 0.13, 0.30), (0.50, 0.32, 0.02), (0.05, 0.22, 0.09), (0.45, 0.20, 0.25)))]
manta_bebe = plano("tapete_bebe", (0.33, 0.40, 0.42), 0.98, (10.0, 160.0))
GX, GY = -7.05, 4.15
cojin("gimnasio_tapete", (GX, GY, PISO + 0.04), (0.95, 0.80, 0.05), manta_bebe, 0.35)
for sentido, mat_j in ((1, juguete[1]), (-1, juguete[3])):
    arco = [(GX + 0.40 * math.cos(a), GY + sentido * 0.33 * math.cos(a), PISO + 0.05 + 0.48 * math.sin(a))
            for a in (math.pi * k / 12 for k in range(13))]
    tubo("gimnasio_arco", arco, 0.017, mat_j)
for dx, dy, largo, mat_j in ((0.0, 0.0, 0.16, juguete[0]), (0.18, 0.12, 0.12, juguete[2]),
                             (-0.17, 0.10, 0.13, juguete[4])):
    h_ = 0.05 + 0.48 * math.sin(math.acos(dx / 0.40))
    tubo("colgante_hilo", [(GX + dx, GY + dy, PISO + h_), (GX + dx, GY + dy, PISO + h_ - largo)], 0.003, laca)
    cojin("colgante", (GX + dx, GY + dy, PISO + h_ - largo - 0.035), (0.07, 0.07, 0.07), mat_j, 1.0)
for k, (x, y, z, giro) in enumerate(((-6.55, 4.72, 0.0, 0.3), (-6.43, 4.83, 0.0, -0.5), (-6.50, 4.77, 0.09, 0.9),
                                     (-6.78, 4.90, 0.0, 0.1), (-6.30, 4.58, 0.0, 1.2))):
    cojin("cubo", (x, y, PISO + z + 0.057), (0.09, 0.09, 0.09), juguete[k % 5], 0.16, (0, 0, giro))
CAJX, CAJY = -7.35, 6.30
caja_j = Lote("juguetero", col, laca, *juguete)
caja_j.caja(CAJX - 0.24, CAJX + 0.24, CAJY - 0.35, CAJY + 0.35, PISO, PISO + 0.38, 0)
caja_j.caja(CAJX - 0.265, CAJX + 0.265, CAJY - 0.375, CAJY + 0.375, PISO + 0.38, PISO + 0.43, 0)
for y_, mat_i in ((-0.20, 2), (0.0, 1), (0.20, 4)):
    caja_j.hexa([(CAJX + 0.24, CAJY + y_ - 0.07, PISO + 0.12), (CAJX + 0.246, CAJY + y_ - 0.07, PISO + 0.12),
                 (CAJX + 0.246, CAJY + y_ + 0.07, PISO + 0.12), (CAJX + 0.24, CAJY + y_ + 0.07, PISO + 0.12),
                 (CAJX + 0.24, CAJY + y_, PISO + 0.27), (CAJX + 0.246, CAJY + y_, PISO + 0.27),
                 (CAJX + 0.246, CAJY + y_ + 0.001, PISO + 0.27), (CAJX + 0.24, CAJY + y_ + 0.001, PISO + 0.27)],
                mat_i)
caja_j.cerrar()
cojin("pelota", (-6.75, 6.15, PISO + 0.10), (0.20, 0.20, 0.20), juguete[0], 1.0)
torno("aros_eje", (-6.25, 5.95, PISO), [(0.0, 0), (0.09, 0), (0.085, 0.02), (0.014, 0.025), (0.014, 0.27),
                                        (0.0, 0.28)], nogal, 24)
for k, r in enumerate((0.085, 0.072, 0.060, 0.048)):
    torno("aro", (-6.25, 5.95, PISO + 0.045 + 0.046 * k),
          [(0.018, 0.0), (r, -0.022), (r + 0.012, 0.0), (r, 0.022), (0.018, 0.0)], juguete[k % 5], 28)

# ---------------------------------------------------------------- luz y cámaras
for lado, huecos in VENTANAS.items():
    for c, z0, an, al in huecos:
        luz = bpy.data.lights.new("luz_ventana", "AREA")
        luz.shape, luz.size, luz.size_y = "RECTANGLE", an, al
        luz.energy, luz.color = 22.0, (1.0, 0.80, 0.58)
        o = bpy.data.objects.new("luz_ventana", luz)
        z = z0 + al / 2
        o.location = {"frente": (c, Y0 - 0.12, z), "atras": (c, Y1 + 0.12, z),
                      "chimenea": (X0 - 0.12, c, z)}[lado]
        hacia = {"frente": (0, 1, -0.2), "atras": (0, -1, -0.2), "chimenea": (1, 0, -0.2)}[lado]
        o.rotation_euler = Vector(hacia).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        col.objects.link(o)
relleno = bpy.data.lights.new("luz_relleno", "AREA")
relleno.size, relleno.energy, relleno.color = 2.5, 18.0, (1.0, 0.86, 0.70)
o = bpy.data.objects.new("luz_relleno", relleno)
o.location = ((X0 + X1) / 2 + 0.6, CH_Y, TECHO - 0.2)
o.visible_camera = False
col.objects.link(o)


def camara(nombre, posicion, punto, lente):
    cam = bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
    cam.data.lens, cam.data.clip_end = lente, 1000
    cam.location = posicion
    cam.rotation_euler = (Vector(punto) - cam.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    return cam


frontal = camara("cam_sala", (X1 - 0.05, 5.2, 2.05), (X0, 5.2, 1.75), 20)
esquina = camara("cam_sala_esquina", (X1 - 0.15, Y0 + 0.2, 2.25), (X0 + 0.9, Y1 - 1.2, 1.4), 18)
planta = camara("cam_sala_planta", ((X0 + X1) / 2, (Y0 + Y1) / 2, 20), ((X0 + X1) / 2, (Y0 + Y1) / 2, 0), 50)
planta.data.type, planta.data.ortho_scale = "ORTHO", 11.5
planta.data.clip_start = 20 - 2.75          # corta todo lo que está arriba de 2.75 m
planta.rotation_euler = (0, 0, 0)

# ---------------------------------------------------------------- luz (fase 4): tarde, todo apagado
from mathutils import noise  # noqa: E402

# arrugas en lo blando
for o in [o for o in col.objects if o.type == "MESH" and o.name.startswith(
        ("sofa_asiento", "sofa_cojin", "sofa_base", "sofa_respaldo", "sofa_brazo", "cojin_suelto", "manta"))]:
    fuerza = 0.016 if o.name.startswith(("manta", "cojin_suelto")) else 0.009
    normales = [v.normal.copy() for v in o.data.vertices]
    for v, n in zip(o.data.vertices, normales):
        v.co += n * fuerza * noise.fractal(v.co * 9.0 + o.location * 3.0, 0.8, 2.0, 4)

# leña y ceniza en el hogar
corteza_l = plano("lena_corteza", (0.055, 0.032, 0.018), 0.95, (14.0, 60.0))
corte = plano("lena_corte", (0.30, 0.18, 0.08), 0.8, (30.0, 90.0))
ceniza = plano("ceniza", (0.09, 0.085, 0.08), 1.0, (12.0, 80.0))
bpy.data.materials["hollin"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.03, 0.022, 0.018, 1)


def tronco(centro, largo, radio, giro):
    eje = Vector((math.sin(giro), math.cos(giro), 0))
    u, w = Vector((0, 0, 1)), eje.cross(Vector((0, 0, 1)))
    n, tramos = 18, 10
    v, f = [], []
    for j in range(tramos + 1):
        p = Vector(centro) + eje * largo * (j / tramos - 0.5)
        for k in range(n):
            a = 2 * math.pi * k / n
            r = radio * (1 + 0.14 * noise.noise(Vector((k * 0.9, j * 0.35, giro * 7))))
            v.append(tuple(p + (u * math.cos(a) + w * math.sin(a)) * r))
    for j in range(tramos):
        for k in range(n):
            q = j * n
            f.append((q + k, q + (k + 1) % n, q + n + (k + 1) % n, q + n + k))
    pieza("tronco", v, f, corteza_l, False)
    pieza("tronco_corte", v[:n] + v[-n:], [tuple(range(n))[::-1], tuple(range(n, 2 * n))], corte, False)


for dx, dz, radio, giro, largo in ((-0.10, 0.195, 0.062, 0.05, 0.62), (0.04, 0.19, 0.055, -0.08, 0.56),
                                   (-0.03, 0.29, 0.050, 0.22, 0.52)):
    tronco((x_f - 0.17 + dx, CH_Y, PISO + dz), largo, radio, giro)
cojin("cenizas", (x_f - 0.18, CH_Y, PISO + 0.012), (0.30, 0.66, 0.04), ceniza, 0.6)

# sol rasante por las ventanas traseras
sol = bpy.data.objects["sol"]
sol.rotation_euler = Vector((-0.42, -0.84, -0.34)).to_track_quat("-Z", "Y").to_euler()
sol.data.energy, sol.data.color, sol.data.angle = 14.0, (1.0, 0.66, 0.36), math.radians(0.8)

# menos relleno: la penumbra es parte de la referencia
for o in col.objects:
    if o.type == "LIGHT" and o.name.startswith("luz_ventana"):
        o.data.energy = 9.0 if o.location.y > Y1 else 5.0
    if o.type == "LIGHT" and o.name.startswith("luz_relleno"):
        o.data.energy = 3.0
bpy.data.materials["opalina"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.15
hogar = bpy.data.lights.new("luz_hogar", "AREA")
hogar.size, hogar.energy, hogar.color = 0.5, 0.9, (1.0, 0.82, 0.62)
o = bpy.data.objects.new("luz_hogar", hogar)
o.location = (x_f + 0.35, CH_Y, PISO + 0.55)
o.rotation_euler = Vector((-1, 0, -0.5)).to_track_quat("-Z", "Y").to_euler()
o.visible_camera = False
col.objects.link(o)

# polvo en el aire: hace visibles los haces de sol
polvo = bpy.data.materials.new("polvo")
polvo.use_nodes = True
t_ = polvo.node_tree
t_.nodes.remove(t_.nodes["Principled BSDF"])
vol = t_.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (1.0, 0.90, 0.76, 1)
vol.inputs["Density"].default_value = 0.045
vol.inputs["Anisotropy"].default_value = 0.45
t_.links.new(vol.outputs[0], t_.nodes["Material Output"].inputs["Volume"])
aire = Lote("aire", col, polvo)
aire.caja(X0 + 0.01, X1 - 0.01, Y0 + 0.01, Y1 - 0.01, PISO + 0.01, TECHO - 0.01)
o_aire = aire.cerrar()
o_aire.display_type = "WIRE"

materiales.usar_cycles(scene, muestras=512)
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.view_settings.exposure = 0.75
if "prueba" in sys.argv:
    scene.render.resolution_percentage = 50
    scene.cycles.samples = 128
for nombre, cam in (("frente", frontal), ("esquina", esquina)):
    scene.camera = cam
    scene.render.filepath = os.path.join(AQUI, "render", f"sala4-{nombre}.png")
    bpy.ops.render.render(write_still=True)

scene.camera = frontal
scene.render.filepath = "//render/sala.png"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "sala.blend"), copy=True)
