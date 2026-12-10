"""Planta alta: rellano, pasillo, recámara principal y recámara chica, sobre la escalera.

    blender -b cocina.blend --python planta_alta.py [-- prueba]     -> alta.blend
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from comun import *  # noqa: E402,F403
import comun  # noqa: E402

iniciar("planta_alta")
PISO, TECHO = 3.50, 5.90
X0, X1, Y0, Y1 = 0.2, 6.3, 0.2, 8.8
HX, HY0, HY1 = 5.2, 4.75, 8.35                       # cubo de la escalera
DIV_Y, DIV_X, PUERTA = 3.9, 3.9, 2.05
nogal, bronce, yeso, moldura = M("nogal"), M("bronce"), M("yeso"), M("moldura")
loza, hierro, barro, lana = M("loza"), M("hierro"), M("barro"), M("lana_roja")
gasa = M("gasa")
sabana = material("sabana", (0.55, 0.51, 0.42), 0.95, grano=(6.0, 200.0))
colcha = material("colcha", (0.045, 0.075, 0.12), 0.97, grano=(7.0, 160.0))
colcha2 = material("colcha_verde", (0.06, 0.10, 0.045), 0.97, grano=(7.0, 160.0))
espejo = material("espejo", (0.75, 0.75, 0.78), 0.03, 1.0)
paisaje = [M(f"oleo_{i}") for i in range(3)]

if "escalera_cubo" in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects["escalera_cubo"])
for o in [o for o in bpy.context.scene.objects if o.name.startswith(
        ("principal_frente_vidrio_1", "principal_derecha_vidrio_3", "principal_derecha_vidrio_4",
         "principal_izquierda_vidrio_1", "principal_atras_vidrio_1", "principal_atras_vidrio_2"))]:
    bpy.data.objects.remove(o)

# ---------------------------------------------------------------- piso, techo y cubo
duela("alta_duela_a", X0, HX, Y0, Y1, PISO)
duela("alta_duela_b", HX, X1, Y0, HY0, PISO)
duela("alta_duela_c", HX, X1, HY1, Y1, PISO)
for x0, x1, y0, y1 in ((X0, HX, Y0, Y1), (HX, X1, Y0, HY0), (HX, X1, HY1, Y1)):
    caja("entrepiso", x0, x1, y0, y1, 3.36, PISO - 0.015, yeso)
caja("canto_lado", HX - 0.03, HX + 0.004, HY0, HY1, 3.28, PISO + 0.01, moldura)
caja("canto_frente", HX, X1, HY0 - 0.004, HY0 + 0.025, 3.28, PISO + 0.01, moldura)
caja("canto_fondo", HX, X1, HY1 - 0.025, HY1 + 0.004, 3.36, PISO - 0.041, moldura)
caja("cubo_papel", X1 - 0.006, X1 + 0.02, HY0, HY1, 3.30, PISO, M("papel"))
caja("alta_techo", X0, X1, Y0, Y1, TECHO, TECHO + 0.06, yeso)


def barandal(a, b):
    a, b = Vector((*a, PISO)), Vector((*b, PISO))
    n = max(1, int((b - a).length / 0.13))
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        torno("barandal_barrote", p, [(0.016, 0), (0.016, 0.1), (0.01, 0.13), (0.021, 0.38), (0.01, 0.7), (0.013, 0.88)], nogal, 10)
    tubo("barandal_pasamanos", [a + Vector((0, 0, 0.89)), b + Vector((0, 0, 0.89))], 0.032, nogal)
    for p in (a, b):
        caja("barandal_poste", p.x - 0.045, p.x + 0.045, p.y - 0.045, p.y + 0.045, PISO, PISO + 0.98, nogal, 0.008)


barandal((HX - 0.02, HY0 - 0.03), (HX - 0.02, HY1))
barandal((HX - 0.02, HY0 - 0.03), (X1 - 0.07, HY0 - 0.03))

# ---------------------------------------------------------------- muros y divisiones
V = (3.9, 0.9, 1.3)                                  # ventanas: z0, ancho, alto


def ventana(c):
    return (c, *V)


m_frente = pared("alta_frente", "x", Y0, 1, X0, X1, PISO, TECHO, [ventana(3.25)], None)
m_atras = pared("alta_atras", "x", Y1, -1, X0, X1, PISO, TECHO, [ventana(1.8), ventana(4.7)], None)
m_izq = pared("alta_izq", "y", X0, 1, Y0, Y1, PISO, TECHO, [ventana(1.1)], None)
m_der = pared("alta_der", "y", X1, -1, Y0, Y1, PISO, TECHO, [ventana(2.3), ventana(6.4)], None)
d1 = (4.6, PISO, 0.95, PUERTA)                        # puerta de la recámara principal
d2 = (5.45, PISO, 0.95, PUERTA)                       # puerta de la recámara chica
for x0, x1, z0 in ((X0, d1[0] - 0.475, PISO), (d1[0] + 0.475, X1, PISO), (d1[0] - 0.475, d1[0] + 0.475, PISO + PUERTA)):
    caja("div_y", x0, x1, DIV_Y - 0.05, DIV_Y + 0.05, z0, TECHO, yeso)
for y0, y1, z0 in ((DIV_Y + 0.05, d2[0] - 0.475, PISO), (d2[0] + 0.475, Y1, PISO), (d2[0] - 0.475, d2[0] + 0.475, PISO + PUERTA)):
    caja("div_x", DIV_X - 0.05, DIV_X + 0.05, y0, y1, z0, TECHO, yeso)
m_cab = pared("div_y_rec", "x", DIV_Y - 0.05, -1, X0, X1, PISO, TECHO, [d1], None)
pared("div_y_pas", "x", DIV_Y + 0.05, 1, DIV_X + 0.05, X1, PISO, TECHO, [d1], None)
pared("div_y_chica", "x", DIV_Y + 0.05, 1, X0, DIV_X - 0.05, PISO, TECHO, [], None)
m_chica = pared("div_x_chica", "y", DIV_X - 0.05, -1, DIV_Y + 0.05, Y1, PISO, TECHO, [d2], None)
m_pas = pared("div_x_pas", "y", DIV_X + 0.05, 1, DIV_Y + 0.05, Y1, PISO, TECHO, [d2], None)

# hojas de puerta abiertas
caja("hoja_1", d1[0] - 0.475, d1[0] - 0.435, DIV_Y - 0.97, DIV_Y - 0.07, PISO + 0.01, PISO + PUERTA - 0.02, nogal, 0.008)
torno("pomo", (d1[0] - 0.40, DIV_Y - 0.88, PISO + 1.0), [(0, -0.03), (0.03, 0), (0, 0.03)], bronce, 12)
caja("hoja_2", DIV_X - 0.97, DIV_X - 0.07, d2[0] + 0.435, d2[0] + 0.475, PISO + 0.01, PISO + PUERTA - 0.02, nogal, 0.008)
torno("pomo", (DIV_X - 0.88, d2[0] + 0.40, PISO + 1.0), [(0, -0.03), (0.03, 0), (0, 0.03)], bronce, 12)

for muro, c in ((m_frente, 3.25), (m_atras, 1.8), (m_atras, 4.7), (m_izq, 1.1), (m_der, 2.3), (m_der, 6.4)):
    cortinas(muro, c, V[0], V[1], V[2], gasa, bronce)


# ---------------------------------------------------------------- muebles
def cama(x, y_cab, ancho, largo, cubierta):
    """Cabecera en y_cab; la cama se extiende hacia -Y (largo negativo: hacia +Y)."""
    s = 1 if largo > 0 else -1
    L = abs(largo)
    pie = y_cab - s * L

    def tramo(a, b):
        return min(a, b), max(a, b)

    for px in (x - ancho / 2, x + ancho / 2):
        for py, h in ((y_cab - s * 0.05, 1.15), (pie + s * 0.05, 0.72)):
            torno("cama_poste", (px, py, PISO), [(0.035, 0), (0.045, 0.3), (0.032, 0.42), (0.042, h - 0.08), (0.025, h - 0.05), (0.04, h - 0.02), (0, h + 0.02)], nogal, 14)
    for py, h in ((y_cab - s * 0.05, 1.0), (pie + s * 0.05, 0.62)):
        caja("cama_travesano", x - ancho / 2, x + ancho / 2, py - 0.02, py + 0.02, PISO + h - 0.1, PISO + h, nogal, 0.008)
        a = x - ancho / 2 + 0.1
        while a < x + ancho / 2 - 0.08:
            caja("cama_barrote", a, a + 0.035, py - 0.01, py + 0.01, PISO + 0.34, PISO + h - 0.1, nogal)
            a += 0.14
    y0, y1 = tramo(y_cab - s * 0.07, pie + s * 0.07)
    caja("cama_base", x - ancho / 2, x + ancho / 2, y0, y1, PISO + 0.26, PISO + 0.36, nogal, 0.008)
    cy = (y0 + y1) / 2
    blando("colchon", (x, cy, PISO + 0.45), (ancho - 0.04, y1 - y0, 0.20), sabana, 0.2)
    blando("colcha", (x, cy - s * L * 0.14, PISO + 0.505), (ancho + 0.07, (y1 - y0) * 0.72, 0.17), cubierta, 0.2)
    n = 2 if ancho > 1.2 else 1
    for k in range(n):
        blando("almohada", (x + (k - (n - 1) / 2) * 0.68, y_cab - s * 0.34, PISO + 0.62), (0.60, 0.38, 0.15), sabana, 0.55)


def buro(x, y):
    caja("buro", x - 0.22, x + 0.22, y - 0.2, y + 0.2, PISO + 0.12, PISO + 0.58, nogal, 0.012)
    for dx in (-0.19, 0.19):
        for dy in (-0.17, 0.17):
            torno("buro_pata", (x + dx, y + dy, PISO), [(0.018, 0), (0.026, 0.12)], nogal, 8)
    torno("quinque", (x, y, PISO + 0.58), [(0, 0), (0.07, 0), (0.03, 0.05), (0.065, 0.11), (0.025, 0.17), (0.035, 0.19), (0.022, 0.30), (0, 0.30)], bronce, 18)


def silla(x, y, giro):
    originales = [o for o in bpy.data.objects if o.name.startswith("silla_") and abs(o.location.z - 0.615) < 0.01]
    base = bpy.data.objects["silla_asiento"]
    grupo = [o for o in originales if (o.location - base.location).length < 0.01]
    for o in grupo:
        c = o.copy()
        comun.col.objects.link(c)
        c.location, c.rotation_euler = (x, y, PISO), (0, 0, math.radians(giro))


def tapete(x, y, ancho, largo):
    for k, (m, d) in enumerate((("tapete_orilla", 0.0), ("tapete_crema", 0.12), ("tapete_campo", 0.17))):
        caja("tapete", x - ancho / 2 + d, x + ancho / 2 - d, y - largo / 2 + d, y + largo / 2 - d,
             PISO, PISO + 0.006 + 0.002 * k, M(m))


# recámara principal
cama(1.75, DIV_Y - 0.07, 1.65, 2.1, colcha)
buro(0.62, 3.6)
buro(2.88, 3.6)
tapete(1.75, 1.9, 2.4, 1.8)
caja("comoda", 4.5, 5.8, Y0 + 0.03, Y0 + 0.53, PISO + 0.1, PISO + 0.92, nogal, 0.012)
for k in range(3):
    z = PISO + 0.16 + k * 0.25
    caja("cajon", 4.55, 5.75, Y0 + 0.53, Y0 + 0.548, z, z + 0.22, nogal, 0.012)
    for x in (4.85, 5.45):
        torno("perilla_r", (x, Y0 + 0.565, z + 0.11), [(0, -0.018), (0.018, 0), (0, 0.018)], bronce, 10)
caja("espejo_marco", 4.78, 5.52, Y0 + 0.02, Y0 + 0.05, PISO + 1.05, PISO + 1.95, nogal, 0.01)
caja("espejo", 4.84, 5.46, Y0 + 0.05, Y0 + 0.056, PISO + 1.11, PISO + 1.89, espejo)
torno("florero", (4.75, Y0 + 0.28, PISO + 0.92), [(0, 0), (0.05, 0), (0.08, 0.1), (0.03, 0.22), (0.045, 0.26), (0, 0.25)], barro)
blando("baul", (1.75, 1.5, PISO + 0.23), (1.0, 0.42, 0.44), M("cuero"), 0.12)
for x in (1.5, 2.0):
    caja("fleje", x - 0.025, x + 0.025, 1.285, 1.715, PISO + 0.005, PISO + 0.458, hierro, 0.004)
silla(5.7, 3.2, 130)
cuadro(m_cab, 1.75, PISO + 1.65, 0.8, 0.5, paisaje)

# recámara chica
cama(0.82, DIV_Y + 0.07, 1.0, -2.0, colcha2)
tapete(2.2, 6.0, 1.7, 1.4)
caja("escritorio", 1.05, 2.6, Y1 - 0.62, Y1 - 0.05, PISO + 0.72, PISO + 0.76, nogal, 0.008)
for x in (1.09, 2.52):
    for y in (Y1 - 0.58, Y1 - 0.11):
        caja("escritorio_pata", x, x + 0.04, y, y + 0.04, PISO, PISO + 0.72, nogal)
silla(1.8, Y1 - 0.85, 8)
for k, (x, g) in enumerate(((1.3, 0.04), (1.31, 0.03), (1.3, 0.035))):
    caja("libro_esc", x + 0.01 * k, x + 0.2, Y1 - 0.45, Y1 - 0.2, PISO + 0.76 + 0.036 * k, PISO + 0.76 + 0.036 * k + g, M(f"libro_{k}"), 0.003)
caja("hoja_papel", 1.65, 1.95, Y1 - 0.5, Y1 - 0.28, PISO + 0.76, PISO + 0.762, loza)
torno("vela_esc", (2.4, Y1 - 0.3, PISO + 0.76), [(0, 0), (0.06, 0), (0.06, 0.012), (0.018, 0.015), (0.018, 0.14), (0, 0.145)], loza, 14)
# librero contra la división
for y in (7.1, 8.2):
    caja("librero_lado", DIV_X - 0.30, DIV_X - 0.06, y, y + 0.025, PISO, PISO + 1.55, nogal)
for z in (0.08, 0.52, 0.96, 1.40):
    caja("librero_tabla", DIV_X - 0.30, DIV_X - 0.06, 7.125, 8.2, PISO + z, PISO + z + 0.025, nogal)
    if z < 1.4:
        y = 7.15
        while y < 8.1:
            g, h = rnd.uniform(0.025, 0.05), rnd.uniform(0.22, 0.36)
            caja("libro_l", DIV_X - 0.27, DIV_X - 0.10, y, y + g, PISO + z + 0.025, PISO + z + 0.025 + h, M(f"libro_{rnd.randrange(7)}"), 0.003)
            y += g + 0.004
# guitarra recargada junto a la cama
contorno = [(0, 0), (0.13, 0.02), (0.18, 0.12), (0.16, 0.22), (0.11, 0.28), (0.14, 0.36), (0.12, 0.45), (0.05, 0.49)]
lado = contorno + [(-x, z) for x, z in reversed(contorno[1:])]
n = len(lado)
v = [(x, y, z) for y in (0.0, 0.10) for x, z in lado]
f = [list(range(n)), list(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
madera_g = material("guitarra", (0.40, 0.18, 0.045), 0.25, grano=(3.0, 40.0))
cuerpo = pieza("guitarra", v, f, madera_g, False)
partes = [cuerpo, caja("g_mastil", -0.028, 0.028, -0.015, 0.02, 0.45, 0.90, nogal),
          caja("g_pala", -0.045, 0.045, -0.015, 0.012, 0.90, 1.04, nogal, 0.01),
          caja("g_puente", -0.06, 0.06, -0.012, 0.0, 0.10, 0.125, nogal)]
boca = torno("g_boca", (0, 0, 0), [(0, 0), (0.052, 0), (0, 0.001)], hierro, 28)
boca.location, boca.rotation_euler = (0, -0.002, 0.29), (math.radians(90), 0, 0)
partes.append(boca)
partes += [tubo("g_cuerda", [(x, -0.02, 0.11), (x * 0.5, -0.022, 0.92)], 0.0008, loza) for x in (-0.03, -0.018, -0.006, 0.006, 0.018, 0.03)]
raiz = bpy.data.objects.new("guitarra_raiz", None)
comun.col.objects.link(raiz)
for o in partes:
    o.parent = raiz
raiz.location, raiz.rotation_euler = (0.34, 6.55, PISO + 0.02), (math.radians(-6), 0, math.radians(75))
cuadro(m_chica, 4.4, PISO + 1.55, 0.5, 0.65, paisaje)

# pasillo
caja("camino_pasillo", 4.25, 4.9, 4.2, 8.4, PISO, PISO + 0.008, lana)
cuadro(m_pas, 7.0, PISO + 1.5, 0.45, 0.34, paisaje)
cuadro(m_pas, 7.7, PISO + 1.55, 0.30, 0.40, paisaje)

# ---------------------------------------------------------------- luz: tarde, todo apagado
calida = (1.0, 0.80, 0.58)
z = V[0] + V[2] / 2
for pos, hacia, e in (((3.25, Y0 - 0.12, z), (0, 1, -0.2), 14), ((X0 - 0.12, 1.1, z), (1, 0, -0.2), 10),
                      ((X1 + 0.12, 2.3, z), (-1, 0, -0.2), 18), ((X1 + 0.12, 6.4, z), (-1, 0, -0.2), 18),
                      ((1.8, Y1 + 0.12, z), (0, -1, -0.2), 22), ((4.7, Y1 + 0.12, z), (0, -1, -0.2), 14)):
    luz_area("luz_alta_ventana", pos, hacia, 0.9, 1.3, e, calida)
for x, y, e in ((3.2, 2.0, 18.0), (2.0, 6.4, 12.0), (4.55, 5.6, 7.0)):
    luz_area("luz_alta_relleno", (x, y, TECHO - 0.15), (0, 0, -1), 1.0, 1.0, e)

vistas = [
    ("recamara", camara("cam_recamara", (5.9, 0.75, 5.35), (1.5, 3.0, 4.15), 19)),
    ("comoda", camara("cam_comoda", (0.8, 2.9, 5.2), (5.2, 0.6, 4.3), 20)),
    ("chica", camara("cam_chica", (2.55, 4.15, 5.3), (1.1, 7.8, 4.05), 18)),
    ("rellano", camara("cam_rellano", (4.35, 4.3, 5.35), (5.6, 7.6, 3.6), 17)),
]
terminar(vistas, "alta", "alta.blend", 1.0)
