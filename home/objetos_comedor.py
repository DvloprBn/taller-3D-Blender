"""Comedor y entrada. Fase 3: vajilla, repisas, reloj, cuadros, cortinas y objetos. Fase 4: luz.

    blender -b comedor.blend --python objetos_comedor.py [-- prueba]     -> comedor3.blend
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from comun import *  # noqa: E402,F403
import comun  # noqa: E402

iniciar("objetos_comedor")
PISO, TECHO = 0.615, 3.30
X0, X1, Y0, TAB_Y, EX1 = 0.2, 6.3, 0.2, 6.4, -0.2
MX, MY, MESA = 2.85, 3.35, PISO + 0.775
nogal, bronce, cera = M("nogal"), M("bronce"), M("moldura")
loza = material("loza", (0.62, 0.60, 0.52), 0.18)
azul = material("loza_azul", (0.05, 0.09, 0.19), 0.2)
barro = material("barro", (0.20, 0.07, 0.03), 0.6)
vidrio_v = material("frasco", (0.12, 0.20, 0.14), 0.08)
vidrio_v.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.85
lana = material("lana_roja", (0.16, 0.025, 0.018), 0.97, grano=(8.0, 190.0))
cuero = material("cuero", (0.10, 0.045, 0.018), 0.55, grano=(10.0, 90.0))
gasa = bpy.data.materials.get("gasa") or material("gasa", (0.72, 0.68, 0.58), 0.9)
paisaje = [material(f"oleo_{i}", c, 0.7, grano=(7.0, 90.0)) for i, c in enumerate((
    (0.06, 0.06, 0.02), (0.30, 0.17, 0.04), (0.20, 0.26, 0.30)))]


def plato(x, y, z, r=0.12, mat=loza):
    torno("plato", (x, y, z), [(0, 0), (r * 0.65, 0), (r, 0.018), (r * 0.96, 0.024), (r * 0.62, 0.008), (0, 0.008)], mat)


def taza(x, y, z, mat=loza):
    torno("taza", (x, y, z), [(0, 0), (0.032, 0), (0.040, 0.085), (0.034, 0.085), (0.028, 0.008), (0, 0.008)], mat)
    tubo("asa", [(x + 0.036, y, z + 0.065), (x + 0.062, y, z + 0.055), (x + 0.058, y, z + 0.03),
                 (x + 0.035, y, z + 0.022)], 0.006, mat)


def jarra(x, y, z, mat, e=1.0):
    torno("jarra", (x, y, z), [(r * e, h * e) for r, h in
          ((0, 0), (0.055, 0), (0.085, 0.07), (0.07, 0.14), (0.045, 0.19), (0.055, 0.23), (0.048, 0.23), (0, 0.18))], mat)


# ---------------------------------------------------------------- mesa puesta
for dx, dy in ((-0.5, -0.34), (0.5, -0.34), (-0.5, 0.34), (0.5, 0.34), (-0.88, 0), (0.88, 0)):
    plato(MX + dx, MY + dy, MESA)
    taza(MX + dx + (0.17 if abs(dy) else 0), MY + dy + (0 if abs(dy) else 0.19), MESA)
blando("camino_mesa", (MX, MY, MESA + 0.002), (1.15, 0.30, 0.004), lana, 0.15)
jarra(MX - 0.12, MY, MESA + 0.004, barro, 1.15)
for k in range(11):                                                       # ramas secas
    a, r = k * 2.4, rnd.uniform(0.05, 0.17)
    tubo("rama_seca", [(MX - 0.12, MY, MESA + 0.22), (MX - 0.12 + r * 0.4 * math.cos(a), MY + r * 0.4 * math.sin(a), MESA + 0.38),
                       (MX - 0.12 + r * math.cos(a), MY + r * math.sin(a), MESA + rnd.uniform(0.45, 0.58))],
         0.0025, material("rama_seca", (0.30, 0.20, 0.08), 0.9))
torno("frutero", (MX + 0.34, MY, MESA), [(0, 0), (0.06, 0), (0.13, 0.06), (0.15, 0.075), (0.12, 0.062), (0.05, 0.015), (0, 0.015)], azul)
for dx, dy, dz in ((-0.05, 0.02, 0.055), (0.05, -0.03, 0.055), (0.03, 0.055, 0.055), (0.0, 0.01, 0.11)):
    torno("manzana", (MX + 0.34 + dx, MY + dy, MESA + dz - 0.038),
          [(0, 0.006), (0.025, 0), (0.042, 0.03), (0.036, 0.062), (0.012, 0.072), (0, 0.062)],
          material("manzana", (0.28, 0.03, 0.015), 0.35), 14)

# ---------------------------------------------------------------- aparador con vajilla (muro de entrada)
AX0, AX1, AY0, AY1 = X0 + 0.02, X0 + 0.50, 0.85, 2.65
caja("aparador", AX0, AX1, AY0, AY1, PISO + 0.12, PISO + 0.86, nogal, 0.008)
caja("aparador_tapa", AX0, AX1 + 0.04, AY0 - 0.04, AY1 + 0.04, PISO + 0.86, PISO + 0.90, nogal, 0.006)
for y in (AY0 + 0.05, AY1 - 0.11):
    for x in (AX0 + 0.02, AX1 - 0.08):
        caja("aparador_pata", x, x + 0.06, y, y + 0.06, PISO, PISO + 0.12, nogal)
for k in range(3):
    a = AY0 + 0.06 + k * 0.58
    caja("aparador_puerta", AX1, AX1 + 0.018, a, a + 0.52, PISO + 0.18, PISO + 0.64, nogal, 0.012)
    caja("aparador_cajon", AX1, AX1 + 0.018, a, a + 0.52, PISO + 0.68, PISO + 0.82, nogal, 0.012)
    for z in (0.75, 0.42):
        torno("perilla", (AX1 + 0.035, a + 0.26, PISO + z), [(0, -0.018), (0.018, 0), (0, 0.018)], bronce, 12)
for z in (PISO + 1.32, PISO + 1.72):
    caja("repisa", X0, X0 + 0.20, AY0 + 0.1, AY1 - 0.1, z, z + 0.028, nogal, 0.004)
    for y in (AY0 + 0.2, AY1 - 0.2):
        tubo("mensula", [(X0 + 0.02, y, z - 0.16), (X0 + 0.06, y, z - 0.06), (X0 + 0.16, y, z - 0.01)], 0.012, nogal)
    for k in range(5):                                                     # platos parados
        y = AY0 + 0.30 + k * 0.30
        torno_o = torno("plato_pared", (0, 0, 0), [(0, 0), (0.08, 0), (0.12, 0.016), (0, 0.016)], loza if k % 2 else azul)
        torno_o.location, torno_o.rotation_euler = (X0 + 0.035, y, z + 0.15), (0, math.radians(80), 0)
for k, y in enumerate((1.05, 1.28, 1.5)):
    jarra(X0 + 0.24, y, PISO + 0.90, loza if k != 1 else azul, 0.85 + 0.1 * k)
for k in range(4):
    plato(X0 + 0.28, 2.15, PISO + 0.90 + k * 0.016, 0.13)
for y in (2.42, 2.55):
    torno("frasco", (X0 + 0.2, y, PISO + 0.90), [(0, 0), (0.05, 0), (0.052, 0.14), (0.034, 0.16), (0.036, 0.19), (0, 0.19)], vidrio_v)

# ---------------------------------------------------------------- reloj y cuadros
muro_tab = Muro("tab", "x", TAB_Y, -1, None)
reloj = Lote("reloj_caja", comun.col, nogal)
muro_tab.pieza(reloj, 3.75, 4.09, PISO + 1.28, PISO + 1.92, 0, 0.09)
muro_tab.pieza(reloj, 3.72, 4.12, PISO + 1.92, PISO + 1.98, 0, 0.11)
muro_tab.pieza(reloj, 3.80, 4.04, PISO + 1.20, PISO + 1.28, 0, 0.07)
reloj.cerrar()
cz, cy = PISO + 1.70, TAB_Y - 0.095
for nombre, r, mat, d in (("reloj_aro", 0.125, bronce, 0.0), ("reloj_cara", 0.110, loza, 0.008)):
    o = torno(nombre, (0, 0, 0), [(0, 0), (r, 0), (r, 0.006), (0, 0.006)], mat, 40)
    o.location, o.rotation_euler = (3.92, cy - d, cz), (math.radians(90), 0, 0)
hierro = material("hierro", (0.012, 0.011, 0.01), 0.45, 0.8)
for k in range(12):
    a = k * math.pi / 6
    tubo("hora", [(3.92 + 0.085 * math.sin(a), cy - 0.017, cz + 0.085 * math.cos(a)),
                  (3.92 + 0.100 * math.sin(a), cy - 0.017, cz + 0.100 * math.cos(a))], 0.003, hierro)
tubo("manecilla", [(3.92, cy - 0.02, cz), (3.88, cy - 0.02, cz + 0.045)], 0.004, hierro)
tubo("manecilla", [(3.92, cy - 0.02, cz), (3.985, cy - 0.02, cz + 0.05)], 0.0028, hierro)
tubo("pendulo", [(3.92, cy, PISO + 1.55), (3.92, cy, PISO + 1.36)], 0.003, bronce)
o = torno("lenteja", (0, 0, 0), [(0, 0), (0.035, 0), (0, 0.012)], bronce)
o.location, o.rotation_euler = (3.92, cy, PISO + 1.35), (math.radians(90), 0, 0)
cuadro(muro_tab, 0.85, PISO + 1.55, 0.52, 0.40, paisaje)
cuadro(muro_tab, 4.72, PISO + 1.62, 0.34, 0.44, paisaje)
muro_der = Muro("der", "y", X1, -1, None)
cuadro(muro_der, 3.9, PISO + 1.60, 0.85, 0.55, paisaje)
cuadro(Muro("fr", "x", Y0, 1, None), 1.35, PISO + 1.55, 0.50, 0.62, paisaje)

# ---------------------------------------------------------------- cortinas y tapete
muro_fr = Muro("fr2", "x", Y0, 1, None)
for a in (2.8, 3.7):
    cortinas(muro_fr, a, 1.35, 0.62, 1.45, gasa, bronce)
cortinas(muro_der, 2.3, 1.35, 1.0, 1.45, gasa, bronce)
t_orilla = bpy.data.materials["tapete_orilla"]
t_crema, t_campo = bpy.data.materials["tapete_crema"], bpy.data.materials["tapete_campo"]


def tapete(x, y, ancho, largo):
    for k, (m, d) in enumerate(((t_orilla, 0.0), (t_crema, 0.14), (t_campo, 0.2))):
        caja("tapete", x - ancho / 2 + d, x + ancho / 2 - d, y - largo / 2 + d, y + largo / 2 - d,
             PISO, PISO + 0.006 + 0.002 * k, m)


tapete(MX, MY, 3.3, 2.2)

# ---------------------------------------------------------------- entrada
tapete(-1.7, 4.4, 1.1, 3.0)
for x in (-0.55, -0.37):                                                   # botas junto a la banca
    torno("bota_cana", (x, 5.92, PISO + 0.06), [(0.055, 0), (0.05, 0.12), (0.062, 0.27), (0.052, 0.27)], cuero, 16)
    blando("bota_pie", (x - 0.05, 5.92, PISO + 0.045), (0.24, 0.11, 0.09), cuero, 0.5)
torno("sombrero", (-0.30, 2.68, PISO + 1.66),
      [(0.20, 0), (0.19, 0.012), (0.095, 0.015), (0.085, 0.10), (0.06, 0.12), (0, 0.11)], cuero, 32)
torno("bufanda_nudo", (-0.55, 2.68, PISO + 1.52), [(0, 0), (0.04, 0.03), (0.02, 0.09), (0, 0.1)], lana)
tubo("bufanda", [(-0.55, 2.68, PISO + 1.55), (-0.58, 2.70, PISO + 1.15), (-0.55, 2.72, PISO + 0.82)], 0.028, lana)
blando("manta_banca", (-0.46, 7.05, PISO + 0.515), (0.40, 0.55, 0.09), lana, 0.4)
jarra(-0.45, 6.38, PISO + 0.47, barro, 0.9)

# ---------------------------------------------------------------- fase 4: luz de tarde, todo apagado
luz_area("luz_banca", (-1.9, 6.5, TECHO - 0.15), (0.5, 0, -1), 0.9, 0.9, 11.0)
luz_area("luz_aparador", (2.2, 1.6, TECHO - 0.15), (-0.9, 0, -1), 0.9, 0.9, 9.0)

vistas = [
    ("mesa", camara("cam3_mesa", (0.95, 1.1, 2.15), (3.4, 4.1, 1.2), 24)),
    ("aparador", camara("cam3_aparador", (3.5, 3.9, 2.15), (0.2, 1.55, 1.55), 24)),
    ("reloj", camara("cam3_reloj", (4.8, 1.4, 2.1), (1.8, 6.4, 1.7), 24)),
    ("entrada", camara("cam3_entrada", (-2.45, 7.3, 2.20), (-1.0, 2.4, 1.45), 20)),
]
terminar(vistas, "fase3", "comedor3.blend", 0.95)
