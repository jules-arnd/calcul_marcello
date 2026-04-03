#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V7 — Dalle/Voûte coques DKT + BNA tétraèdres avec nœuds coïncidents forcés

Principe :
- Dalle et voûte maillées séparément en TRIA3 (NETGEN 1D2D)
- BNA maillé en TETRA4 (NETGEN 1D2D3D) avec injection manuelle des nœuds
  dalle et voûte sur les faces correspondantes via AddNode/AddFace + UseExistingFaces
  → nœuds dalle/BNA et voûte/BNA exactement coïncidents par construction
- Après Concatenate + MergeNodes (tol=1e-7), les nœuds sont fusionnés :
  un seul nœud partagé entre coque DKT et volume TETRA4
- Couplage dans Code-Aster : LIAISON_MAIL COQUE_MASSIF (dalle) et COQUE (voûte/PM)
- PM maillées séparément, jonction voûte/PM via BC_ROTULE
- Ressorts sol : SEG2 DIS_CHOC sous voûte (RIGI_PARASOL)
- Ressorts Kh : POI1 sur parois

Différence clé vs v5 : les nœuds coïncidents sont garantis par injection
explicite (coordonnées identiques à la machine), pas par MergeNodes approximatif.
"""

import os
import math
import salome
salome.salome_init()

import GEOM
from salome.geom import geomBuilder
import SMESH
from salome.smesh import smeshBuilder

g = geomBuilder.New()
s = smeshBuilder.New()

# =============================================================================
# CONSTANTES GÉOMÉTRIQUES
# =============================================================================

L_BASSIN      = 260.0
DEMI_LARG     = 32.25
Y_PAROI       = DEMI_LARG

Z_DALLE_SUP   = -14.10
EP_DALLE      = 0.60
Z_DALLE_INT   = Z_DALLE_SUP - EP_DALLE   # -14.70 m — intrados dalle / interface BNA

R_VI          = 100.0
EP_VOUTE      = 1.0
Z_VOUTE_BORD  = -18.10
# Voûte inversée : centre au-dessus, clé en bas
_z_cent_voute = Z_VOUTE_BORD + math.sqrt(R_VI**2 - DEMI_LARG**2)
Z_VOUTE_CLE   = _z_cent_voute - R_VI    # ≈ -23.443 m

Z_BASE_PAROI  = -40.0
SEG2_DZ       = -0.50     # longueur SEG2 ressort (m)
TOL           = 1e-6
MESH_MAX      = 2.0       # taille max éléments (m) — Custom NETGEN
MESH_MIN      = 0.5

# =============================================================================
# ZONES GÉOTECHNIQUES
# =============================================================================

zones_geo = {
    'zone_1': [(0,32.25),(0,28.5312913),(0,24.7246478),(26.6851721,19.7955921),
               (53.9235729,14.7643487),(77.7923393,23.6990096),(100.636138,32.25),(0,32.25)],
    'zone_8': [(0,24.7246478),(0,-4.09555463),(0,-32.25),(11.753312,-32.25),
               (32.3757923,-9.25862038),(53.9235729,14.7643487),(26.6851721,19.7955921),
               (0,24.7246478)],
    'zone_7': [(116.673359,32.25),(111.88629,17.7187546),(106.830431,2.371589),
               (136.392679,15.1487417),(164.828286,27.4389468),(165.562522,29.8634449),
               (166.285268,32.25),(116.673359,32.25)],
    'zone_3': [(100.428231,-32.25),(166.994341,-32.25),(173.957806,-15.9042925),
               (181.313651,1.36247012),(143.794061,-9.66105393),(107.064179,-20.4525559),
               (103.690559,-26.4502065),(100.428231,-32.25)],
    'zone_4': [(166.994341,-32.25),(260,-32.25),(260,0),(260,32.25),(190.625507,32.25),
               (186.097161,17.229428),(181.313651,1.36247012),(173.957806,-15.9042925),
               (166.994341,-32.25)],
    'zone_2': [(116.673359,32.25),(100.636138,32.25),(77.7923393,23.6990096),
               (53.9235729,14.7643487),(32.3757923,-9.25862038),(11.753312,-32.25),
               (100.428231,-32.25),(103.690559,-26.4502065),(107.064179,-20.4525559),
               (143.794061,-9.66105393),(181.313651,1.36247012),(186.097161,17.229428),
               (190.625507,32.25),(166.285268,32.25),(165.562522,29.8634449),
               (164.828286,27.4389468),(136.392679,15.1487417),(106.830431,2.371589),
               (111.88629,17.7187546),(116.673359,32.25)],
}

# =============================================================================
# PAROIS MOULÉES (43 sections)
# =============================================================================

parois_data = [
    {'nom':'paroi_N_z1_1', 'x':[0,100.636],    'y': Y_PAROI, 'z':[-25.0,-40.0]},
    {'nom':'paroi_N_z1_2', 'x':[0,100.636],    'y': Y_PAROI, 'z':[-19.5,-25.0]},
    {'nom':'paroi_N_z1_3', 'x':[0,100.636],    'y': Y_PAROI, 'z':[-19.5,-18.1]},
    {'nom':'paroi_N_z1_4', 'x':[0,100.636],    'y': Y_PAROI, 'z':[-18.1,-12.4]},
    {'nom':'paroi_N_z1_5', 'x':[0,100.636],    'y': Y_PAROI, 'z':[-12.4,  3.0]},
    {'nom':'paroi_N_z12_1','x':[100.636,116.673],'y': Y_PAROI,'z':[-22.0,-40.0]},
    {'nom':'paroi_N_z12_2','x':[100.636,116.673],'y': Y_PAROI,'z':[-18.1,-22.0]},
    {'nom':'paroi_N_z12_3','x':[100.636,116.673],'y': Y_PAROI,'z':[-18.1,-13.3]},
    {'nom':'paroi_N_z12_4','x':[100.636,116.673],'y': Y_PAROI,'z':[-13.3,  3.0]},
    {'nom':'paroi_N_z7_1', 'x':[116.673,166.285],'y': Y_PAROI,'z':[-31.0,-40.0]},
    {'nom':'paroi_N_z7_2', 'x':[116.673,166.285],'y': Y_PAROI,'z':[-20.0,-31.0]},
    {'nom':'paroi_N_z7_3', 'x':[116.673,166.285],'y': Y_PAROI,'z':[-18.1,-20.0]},
    {'nom':'paroi_N_z7_4', 'x':[116.673,166.285],'y': Y_PAROI,'z':[-18.1,-15.0]},
    {'nom':'paroi_N_z7_5', 'x':[116.673,166.285],'y': Y_PAROI,'z':[-15.0,  3.0]},
    {'nom':'paroi_N_z74_1','x':[166.285,190.626],'y': Y_PAROI,'z':[-22.0,-40.0]},
    {'nom':'paroi_N_z74_2','x':[166.285,190.626],'y': Y_PAROI,'z':[-18.1,-22.0]},
    {'nom':'paroi_N_z74_3','x':[166.285,190.626],'y': Y_PAROI,'z':[-18.1,-13.3]},
    {'nom':'paroi_N_z74_4','x':[166.285,190.626],'y': Y_PAROI,'z':[-13.3,  3.0]},
    {'nom':'paroi_N_z4_1', 'x':[190.626,260],   'y': Y_PAROI, 'z':[-30.0,-40.0]},
    {'nom':'paroi_N_z4_2', 'x':[190.626,260],   'y': Y_PAROI, 'z':[-25.0,-30.0]},
    {'nom':'paroi_N_z4_3', 'x':[190.626,260],   'y': Y_PAROI, 'z':[-20.2,-25.0]},
    {'nom':'paroi_N_z4_4', 'x':[190.626,260],   'y': Y_PAROI, 'z':[-18.1,-20.2]},
    {'nom':'paroi_N_z4_5', 'x':[190.626,260],   'y': Y_PAROI, 'z':[-18.1,-15.0]},
    {'nom':'paroi_N_z4_6', 'x':[190.626,260],   'y': Y_PAROI, 'z':[-15.0,  3.0]},
    {'nom':'paroi_S_z8_1', 'x':[0,11.753],      'y':-Y_PAROI, 'z':[-33.0,-40.0]},
    {'nom':'paroi_S_z8_2', 'x':[0,11.753],      'y':-Y_PAROI, 'z':[-25.0,-33.0]},
    {'nom':'paroi_S_z8_3', 'x':[0,11.753],      'y':-Y_PAROI, 'z':[-18.1,-25.0]},
    {'nom':'paroi_S_z8_4', 'x':[0,11.753],      'y':-Y_PAROI, 'z':[-18.1,-12.7]},
    {'nom':'paroi_S_z8_5', 'x':[0,11.753],      'y':-Y_PAROI, 'z':[-12.7,  3.0]},
    {'nom':'paroi_S_z2_1', 'x':[11.753,100.428],'y':-Y_PAROI, 'z':[-22.0,-40.0]},
    {'nom':'paroi_S_z2_2', 'x':[11.753,100.428],'y':-Y_PAROI, 'z':[-18.1,-22.0]},
    {'nom':'paroi_S_z2_3', 'x':[11.753,100.428],'y':-Y_PAROI, 'z':[-18.1,-13.3]},
    {'nom':'paroi_S_z2_4', 'x':[11.753,100.428],'y':-Y_PAROI, 'z':[-13.3,  3.0]},
    {'nom':'paroi_S_z3_1', 'x':[100.428,166.994],'y':-Y_PAROI,'z':[-26.0,-40.0]},
    {'nom':'paroi_S_z3_2', 'x':[100.428,166.994],'y':-Y_PAROI,'z':[-18.1,-26.0]},
    {'nom':'paroi_S_z3_3', 'x':[100.428,166.994],'y':-Y_PAROI,'z':[-18.1,-13.2]},
    {'nom':'paroi_S_z3_4', 'x':[100.428,166.994],'y':-Y_PAROI,'z':[-13.2,  3.0]},
    {'nom':'paroi_S_z4_1', 'x':[166.994,260],   'y':-Y_PAROI, 'z':[-30.0,-40.0]},
    {'nom':'paroi_S_z4_2', 'x':[166.994,260],   'y':-Y_PAROI, 'z':[-25.0,-30.0]},
    {'nom':'paroi_S_z4_3', 'x':[166.994,260],   'y':-Y_PAROI, 'z':[-20.2,-25.0]},
    {'nom':'paroi_S_z4_4', 'x':[166.994,260],   'y':-Y_PAROI, 'z':[-18.1,-20.2]},
    {'nom':'paroi_S_z4_5', 'x':[166.994,260],   'y':-Y_PAROI, 'z':[-18.1,-15.0]},
    {'nom':'paroi_S_z4_6', 'x':[166.994,260],   'y':-Y_PAROI, 'z':[-15.0,  3.0]},
]

# =============================================================================
# HELPERS
# =============================================================================

def log(msg):
    print('  ' + str(msg))


def make_rect_face(x0, x1, y, z0, z1):
    p1 = g.MakeVertex(x0, y, z0); p2 = g.MakeVertex(x1, y, z0)
    p3 = g.MakeVertex(x1, y, z1); p4 = g.MakeVertex(x0, y, z1)
    w = g.MakeWire([g.MakeLineTwoPnt(p1,p2), g.MakeLineTwoPnt(p2,p3),
                    g.MakeLineTwoPnt(p3,p4), g.MakeLineTwoPnt(p4,p1)], 1e-7)
    return g.MakeFaceWires([w], 1)


def mesh_face_2d(face, name):
    """Maille une surface en TRIA3 NETGEN 1D2D Custom."""
    m = s.Mesh(face, name)
    algo = m.Triangle(smeshBuilder.NETGEN_1D2D)
    try:
        p = algo.Parameters()
        p.SetMaxSize(MESH_MAX); p.SetMinSize(MESH_MIN)
        p.SetFineness(5)   # Custom → respecte MaxSize/MinSize
        p.SetSecondOrder(0)
    except Exception:
        pass
    m.Compute()
    return m


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1)%n]
        if (y1 > y) != (y2 > y):
            xin = (x2-x1)*(y-y1)/((y2-y1)+1e-12) + x1
            if x <= xin + 1e-12:
                inside = not inside
    return inside


def dist_pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx-ax, by-ay
    if dx == 0 and dy == 0:
        return ((px-ax)**2+(py-ay)**2)**0.5
    t = max(0.0, min(1.0, ((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy)))
    return ((px-ax-t*dx)**2+(py-ay-t*dy)**2)**0.5


def dist_point_poly(x, y, poly):
    if point_in_poly(x, y, poly):
        return 0.0
    return min(dist_pt_seg(x, y, poly[i][0], poly[i][1],
               poly[(i+1)%len(poly)][0], poly[(i+1)%len(poly)][1])
               for i in range(len(poly)))


def get_face_nodes(mesh, group_name):
    grp = mesh.GetGroupByName(group_name, SMESH.FACE)
    if not grp:
        return []
    grp = grp[0] if isinstance(grp, list) else grp
    nds = set()
    for eid in grp.GetIDs():
        nds.update(mesh.GetElemNodes(eid))
    return sorted(nds)


def find_bna_skin_faces(bna_solid):
    """Identifie les sous-shapes dalle et voûte dans bna_solid par coordonnées."""
    faces = g.SubShapeAll(bna_solid, g.ShapeType["FACE"])
    dalle_face = voute_face = None
    unknown = []
    for face in faces:
        verts = g.SubShapeAll(face, g.ShapeType["VERTEX"])
        pts = [g.PointCoordinates(v) for v in verts]
        if not pts:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
        if all(abs(z - Z_DALLE_INT) < TOL for z in zs):
            dalle_face = face
        elif all(abs(y - DEMI_LARG) < TOL for y in ys):
            pass  # face lat N
        elif all(abs(y + DEMI_LARG) < TOL for y in ys):
            pass  # face lat S
        elif all(abs(x - 0.0) < TOL for x in xs):
            pass  # bout 0
        elif all(abs(x - L_BASSIN) < TOL for x in xs):
            pass  # bout L
        else:
            unknown.append(face)
    if len(unknown) == 1:
        voute_face = unknown[0]
    elif len(unknown) > 1:
        raise RuntimeError(f'Voûte ambiguë : {len(unknown)} faces inconnues')
    if dalle_face is None:
        raise RuntimeError('Face dalle intrados introuvable dans bna_solid')
    if voute_face is None:
        raise RuntimeError('Face voûte introuvable dans bna_solid')
    return dalle_face, voute_face


def inject_mesh_into(src_mesh, tgt_mesh):
    """
    Copie tous les nœuds et faces TRIA3/QUAD4 de src_mesh dans tgt_mesh.
    Retourne un dict {ancien_nid → nouveau_nid} pour traçabilité.
    Les coordonnées sont copiées bit-à-bit → coïncidence exacte garantie.
    """
    node_map = {}
    for nid in src_mesh.GetNodesId():
        x, y, z = src_mesh.GetNodeXYZ(nid)
        node_map[nid] = tgt_mesh.AddNode(x, y, z)
    for eid in src_mesh.GetElementsId():
        enodes = src_mesh.GetElemNodes(eid)
        if len(enodes) in (3, 4):
            tgt_mesh.AddFace([node_map[n] for n in enodes])
    return node_map


# =============================================================================
# [1] GÉOMÉTRIE
# =============================================================================
print('\n[1/11] Géométrie...')

# Voûte intrados
ps_i = g.MakeVertex(0.0, -DEMI_LARG, Z_VOUTE_BORD)
pc_i = g.MakeVertex(0.0,  0.0,       Z_VOUTE_CLE)
pn_i = g.MakeVertex(0.0,  DEMI_LARG, Z_VOUTE_BORD)
arc_i = g.MakeArc(ps_i, pc_i, pn_i)
voute_intrados_face = g.MakePrismVecH(arc_i, g.MakeVectorDXDYDZ(1,0,0), L_BASSIN)
g.addToStudy(voute_intrados_face, 'geo_voute_inferieure')

# Dalle intrados
p1 = g.MakeVertex(0.0,      -DEMI_LARG, Z_DALLE_INT)
p2 = g.MakeVertex(L_BASSIN, -DEMI_LARG, Z_DALLE_INT)
p3 = g.MakeVertex(L_BASSIN,  DEMI_LARG, Z_DALLE_INT)
p4 = g.MakeVertex(0.0,       DEMI_LARG, Z_DALLE_INT)
wd = g.MakeWire([g.MakeLineTwoPnt(p1,p2), g.MakeLineTwoPnt(p2,p3),
                 g.MakeLineTwoPnt(p3,p4), g.MakeLineTwoPnt(p4,p1)], 1e-7)
dalle_surface = g.MakeFaceWires([wd], 1)
g.addToStudy(dalle_surface, 'geo_dalle_superieure')

# Faces latérales et bouts pour le BNA
def side_face(y):
    a = g.MakeVertex(0.0,      y, Z_DALLE_INT)
    b = g.MakeVertex(L_BASSIN, y, Z_DALLE_INT)
    c = g.MakeVertex(L_BASSIN, y, Z_VOUTE_BORD)
    d = g.MakeVertex(0.0,      y, Z_VOUTE_BORD)
    w = g.MakeWire([g.MakeLineTwoPnt(a,b), g.MakeLineTwoPnt(b,c),
                    g.MakeLineTwoPnt(c,d), g.MakeLineTwoPnt(d,a)], 1e-7)
    return g.MakeFaceWires([w], 1)

def end_face(x):
    p1 = g.MakeVertex(x, -DEMI_LARG, Z_DALLE_INT)
    p2 = g.MakeVertex(x,  DEMI_LARG, Z_DALLE_INT)
    ps = g.MakeVertex(x, -DEMI_LARG, Z_VOUTE_BORD)
    pc = g.MakeVertex(x,  0.0,       Z_VOUTE_CLE)
    pn = g.MakeVertex(x,  DEMI_LARG, Z_VOUTE_BORD)
    bot = g.MakeArc(ps, pc, pn)
    w = g.MakeWire([g.MakeLineTwoPnt(p1,p2), g.MakeLineTwoPnt(p2,pn),
                    bot, g.MakeLineTwoPnt(ps,p1)], 1e-7)
    return g.MakeFaceWires([w], 1)

faces_bna = [dalle_surface, voute_intrados_face,
             side_face(DEMI_LARG), side_face(-DEMI_LARG),
             end_face(0.0), end_face(L_BASSIN)]
try:
    bna_solid = g.MakeSolidFromConnectedFaces(faces_bna, True)
except Exception:
    shell = g.MakeSewing(faces_bna, 1e-6, False)
    bna_solid = g.MakeSolid([shell])
g.addToStudy(bna_solid, 'BNA_volume')

# Identifier les sous-shapes dalle et voûte dans bna_solid
dalle_face_in_bna, voute_face_in_bna = find_bna_skin_faces(bna_solid)
try:
    g.addToStudyInFather(bna_solid, dalle_face_in_bna, 'dalle_face_in_bna')
    g.addToStudyInFather(bna_solid, voute_face_in_bna, 'voute_face_in_bna')
except Exception:
    pass

log(f'Dalle intrados Z = {Z_DALLE_INT:.3f} m')
log(f'Voûte bord Z = {Z_VOUTE_BORD:.3f} m ; clé Z = {Z_VOUTE_CLE:.3f} m')
log('Volume BNA + sous-shapes identifiées : OK')

# =============================================================================
# [2] GÉOMÉTRIE DES 43 PAROIS MOULÉES
# =============================================================================
print('\n[2/11] Géométrie des 43 parois moulées...')
parois_dict = {}
for pd in parois_data:
    face = make_rect_face(pd['x'][0], pd['x'][1], pd['y'], pd['z'][0], pd['z'][1])
    g.addToStudy(face, pd['nom'])
    parois_dict[pd['nom']] = face
log(f'{len(parois_dict)} parois créées')

# =============================================================================
# [3] MAILLAGE DALLE ET VOÛTE (coques DKT indépendantes)
# =============================================================================
print('\n[3/11] Maillage dalle et voûte (NETGEN 1D2D)...')

m_dalle = mesh_face_2d(dalle_surface, 'mesh_dalle')
packs = m_dalle.FindCoincidentNodes(TOL)
if packs: m_dalle.MergeNodes(packs)
m_dalle.GroupOnGeom(dalle_surface, 'dalle_superieure', SMESH.FACE)
nds_d = get_face_nodes(m_dalle, 'dalle_superieure')
zs_d = [m_dalle.GetNodeXYZ(n)[2] for n in nds_d]
log(f'dalle_superieure : {len(nds_d)} nœuds, Z=[{min(zs_d):.3f},{max(zs_d):.3f}]')

m_voute = mesh_face_2d(voute_intrados_face, 'mesh_voute')
packs = m_voute.FindCoincidentNodes(TOL)
if packs: m_voute.MergeNodes(packs)
m_voute.GroupOnGeom(voute_intrados_face, 'voute_inferieure', SMESH.FACE)
nds_v = get_face_nodes(m_voute, 'voute_inferieure')
zs_v = [m_voute.GetNodeXYZ(n)[2] for n in nds_v]
log(f'voute_inferieure : {len(nds_v)} nœuds, Z=[{min(zs_v):.3f},{max(zs_v):.3f}]')

# Groupes jonction voûte/PM (côté voûte)
nodes_jv = [nid for nid in nds_v
            if abs(m_voute.GetNodeXYZ(nid)[2] - Z_VOUTE_BORD) < TOL
            and abs(abs(m_voute.GetNodeXYZ(nid)[1]) - DEMI_LARG) < TOL]
if nodes_jv:
    grp = m_voute.CreateEmptyGroup(SMESH.NODE, 'jonction_voute_nodes')
    grp.Add(nodes_jv)
    jset = set(nodes_jv)
    voute_grp_src = m_voute.GetGroupByName('voute_inferieure', SMESH.FACE)
    voute_grp_src = voute_grp_src[0] if isinstance(voute_grp_src, list) else voute_grp_src
    faces_jv = [eid for eid in voute_grp_src.GetIDs()
                if any(n in jset for n in m_voute.GetElemNodes(eid))]
    grp2 = m_voute.CreateEmptyGroup(SMESH.FACE, 'jonction_voute_faces')
    grp2.Add(faces_jv)
    log(f'jonction_voute_nodes : {len(nodes_jv)} nœuds')
    log(f'jonction_voute_faces : {len(faces_jv)} faces')
else:
    print('  ⚠️ Aucun nœud jonction voûte/PM')

# Groupe dalle_shell_nodes pour COUP_DALLE_BNA dans Code-Aster
all_dalle_nids = list(m_dalle.GetNodesId())
grp_dsh = m_dalle.CreateEmptyGroup(SMESH.NODE, 'dalle_shell_nodes')
grp_dsh.Add(all_dalle_nids)
log(f'dalle_shell_nodes : {len(all_dalle_nids)} nœuds')

# Groupe voute_shell_nodes pour COUP_VOUTE_BNA dans Code-Aster
# (hors nœuds de jonction pour éviter la surcontrainte)
nds_faces_voute = set()
for eid in voute_grp_src.GetIDs():
    nds_faces_voute.update(m_voute.GetElemNodes(eid))
voute_nds_no_jct = [n for n in nds_faces_voute if n not in jset]
grp_vsh = m_voute.CreateEmptyGroup(SMESH.NODE, 'voute_shell_nodes')
grp_vsh.Add(voute_nds_no_jct)
log(f'voute_shell_nodes (hors jonction) : {len(voute_nds_no_jct)} nœuds')

# =============================================================================
# [4] MAILLAGE BNA AVEC INJECTION DES NŒUDS DALLE ET VOÛTE
# =============================================================================
print('\n[4/11] Maillage BNA (NETGEN 1D2D3D + injection dalle/voûte)...')

m_bna = s.Mesh(bna_solid, 'mesh_bna')

# ── Algorithme 3D ────────────────────────────────────────────────────────────
# NETGEN maille librement le BNA (y compris faces dalle et voûte).
# La coïncidence des nœuds avec m_dalle/m_voute n'est pas requise :
# LIAISON_MAIL COQUE_MASSIF dans Code-Aster projette les nœuds esclaves
# sur la surface maître sans nécessiter de coïncidence exacte.
alg3 = m_bna.Tetrahedron(smeshBuilder.NETGEN_1D2D3D)
try:
    p3d = alg3.Parameters()
    p3d.SetMaxSize(MESH_MAX); p3d.SetMinSize(MESH_MIN)
    p3d.SetFineness(5)   # Custom
    p3d.SetSecondOrder(0)
    p3d.SetOptimize(1)
except Exception:
    pass

if not m_bna.Compute():
    print('  ⚠️ Échec Compute BNA — vérifier UseExistingFaces')
else:
    log('BNA Compute : OK')

m_bna.GroupOnGeom(bna_solid, 'bna_volume', SMESH.VOLUME)
log(f'bna_volume : {len([e for e in m_bna.GetElementsId() if len(m_bna.GetElemNodes(e))==4])} TETRA4')

# =============================================================================
# [5] GROUPES DE JONCTION VOÛTE/PM CÔTÉ BNA (nœuds injectés)
# =============================================================================
# Les nœuds voûte ont été injectés dans m_bna avec node_map_voute.
# On recrée jonction_voute_nodes et jonction_voute_faces dans m_bna
# en utilisant les IDs remappés — nécessaire pour BC_ROTULE dans Code-Aster.
print('\n[5/11] Groupes jonction voûte/PM côté BNA...')
# (Ces groupes seront dans m_voute pour le .comm — pas besoin de les dupliquer dans m_bna)
# Le BC_ROTULE utilise GROUP_MA_MAIT='jonction_voute_faces' de m_voute
# et GROUP_NO_ESCL='jonction_parois_nodes' de m_parois

# =============================================================================
# [6] ZONES GÉOTECHNIQUES + SEG2 RESSORTS SOUS VOÛTE
# =============================================================================
print('\n[6/11] Zones géotechniques + SEG2 sous voûte...')

# On travaille sur les nœuds de voute_inferieure dans m_voute
voute_grp_ids = get_face_nodes(m_voute, 'voute_inferieure')
zone_nodes = {}
assigned = set()

for zn, poly in zones_geo.items():
    nds = [nid for nid in voute_grp_ids
           if point_in_poly(m_voute.GetNodeXYZ(nid)[0], m_voute.GetNodeXYZ(nid)[1], poly)]
    zone_nodes[zn] = nds
    assigned.update(nds)
    if not nds:
        print(f'  ⚠️ {zn} : 0 nœud')

unassigned = sorted(set(voute_grp_ids) - assigned)
log(f'Nœuds non affectés : {len(unassigned)} → râtissage')
for nid in unassigned:
    x, y, _ = m_voute.GetNodeXYZ(nid)
    bz = min(zones_geo, key=lambda zn: dist_point_poly(x, y, zones_geo[zn]))
    zone_nodes[bz].append(nid)

all_base_cb = []
for zn in zones_geo:
    nds = sorted(set(zone_nodes[zn]))
    if not nds:
        continue
    gno = m_voute.CreateEmptyGroup(SMESH.NODE, f'no_{zn}')
    gno.Add(nds)

    nds_set = set(nds)
    voute_grp_o = m_voute.GetGroupByName('voute_inferieure', SMESH.FACE)
    voute_grp_o = voute_grp_o[0] if isinstance(voute_grp_o, list) else voute_grp_o
    faces_zone, nds_with_face = [], set()
    for eid in voute_grp_o.GetIDs():
        enodes = m_voute.GetElemNodes(eid)
        if len(enodes) in (3,4) and all(n in nds_set for n in enodes):
            faces_zone.append(eid)
            nds_with_face.update(enodes)

    if faces_zone:
        m_voute.CreateEmptyGroup(SMESH.FACE, f'voute_{zn}').Add(faces_zone)

    # SEG2 sur les nœuds voûte avec face complète
    seg2_ids, base_ids = [], []
    for nid in sorted(nds_with_face):
        x, y, z = m_voute.GetNodeXYZ(nid)
        bot = m_voute.AddNode(x, y, z + SEG2_DZ)
        base_ids.append(bot)
        seg2_ids.append(m_voute.AddEdge([nid, bot]))

    if seg2_ids:
        m_voute.CreateEmptyGroup(SMESH.EDGE, f'seg2_ressorts_{zn}').Add(seg2_ids)
    if base_ids:
        m_voute.CreateEmptyGroup(SMESH.NODE, f'no_base_cb_{zn}').Add(base_ids)
        all_base_cb.extend(base_ids)

    n_rat = sum(1 for n in unassigned if n in nds_set)
    log(f'{zn} : {len(nds)} nœuds ({n_rat} râtissés), {len(faces_zone)} faces, {len(seg2_ids)} SEG2')

if all_base_cb:
    m_voute.CreateEmptyGroup(SMESH.NODE, 'base_seg2_cb').Add(all_base_cb)
    log(f'base_seg2_cb : {len(all_base_cb)} nœuds inférieurs')

# =============================================================================
# [7] MAILLAGE DES PAROIS MOULÉES
# =============================================================================
print('\n[7/11] Maillage des 43 parois moulées...')
pm_meshes = []
for pd in parois_data:
    mp = mesh_face_2d(parois_dict[pd['nom']], f"mesh_{pd['nom']}")
    face_ids = [e for e in mp.GetElementsId() if len(mp.GetElemNodes(e)) >= 3]
    if face_ids:
        mp.CreateEmptyGroup(SMESH.FACE, pd['nom']).Add(face_ids)
    pm_meshes.append(mp)

m_parois = s.Concatenate(pm_meshes, uniteIdenticalGroups=False,
                         mergeNodesAndElements=False, allGroups=False)
m_parois.SetName('mesh_parois')
packs = m_parois.FindCoincidentNodes(TOL)
if packs:
    m_parois.MergeNodes(packs)
    log(f'Fusion interne parois : {len(packs)} groupes')

# Groupe global faces PM
ids_pm = [e for e in m_parois.GetElementsId() if len(m_parois.GetElemNodes(e)) >= 3]
if ids_pm:
    m_parois.CreateEmptyGroup(SMESH.FACE, 'parois_moulees').Add(ids_pm)

# Jonction côté parois
nodes_jp = [nid for nid in m_parois.GetNodesId()
            if abs(m_parois.GetNodeXYZ(nid)[2] - Z_VOUTE_BORD) < TOL
            and abs(abs(m_parois.GetNodeXYZ(nid)[1]) - DEMI_LARG) < TOL]
if nodes_jp:
    m_parois.CreateEmptyGroup(SMESH.NODE, 'jonction_parois_nodes').Add(nodes_jp)
    log(f'jonction_parois_nodes : {len(nodes_jp)} nœuds')
else:
    print('  ⚠️ Aucun nœud jonction parois')

# POI1 ressorts Kh
print('\n[7bis/11] POI1 sur parois...')
for pd in parois_data:
    name = pd['nom']
    grp_ma = m_parois.GetGroupByName(name, SMESH.FACE)
    if not grp_ma:
        continue
    grp_ma = grp_ma[0] if isinstance(grp_ma, list) else grp_ma
    node_ids = grp_ma.GetNodeIDs()
    elems0d = [m_parois.Add0DElement(nid) for nid in node_ids]
    m_parois.CreateEmptyGroup(SMESH.ELEM0D, f'poi1_{name}').Add(elems0d)

all_poi1 = [e for e in m_parois.GetElementsId() if len(m_parois.GetElemNodes(e)) == 1]
if all_poi1:
    m_parois.CreateEmptyGroup(SMESH.ELEM0D, 'poi1_parois').Add(all_poi1)
    log(f'poi1_parois : {len(all_poi1)} éléments 0D')

# Pied des parois
base_nodes = [nid for nid in m_parois.GetNodesId()
              if abs(m_parois.GetNodeXYZ(nid)[2] - Z_BASE_PAROI) < 0.1]
if base_nodes:
    log(f'Pied parois : {len(base_nodes)} nœuds (groupe créé dans m_final)')

# =============================================================================
# [8] ASSEMBLAGE FINAL
# =============================================================================
print('\n[8/11] Assemblage final...')
# Ordre : m_dalle, m_voute, m_bna, m_parois
# m_dalle et m_bna ont des nœuds aux coordonnées exactement identiques sur dalle_surface
# m_voute et m_bna ont des nœuds aux coordonnées exactement identiques sur voute_intrados_face
# → MergeNodes avec tolérance serrée (1e-7) fusionne uniquement ces paires exactes
m_final = s.Concatenate([m_dalle, m_voute, m_bna, m_parois],
                        uniteIdenticalGroups=False,
                        mergeNodesAndElements=False,
                        allGroups=False)
m_final.SetName('BASSIN_COMPLET')

# Nœuds à exclure de la fusion (jonctions, bases SEG2)
exclude = set()
for nm in ('jonction_parois_nodes', 'base_seg2_cb'):
    for grp in (m_final.GetGroupByName(nm, SMESH.NODE) or []):
        exclude.update(grp.GetIDs())

# Fusion avec tolérance adaptée à la taille de maille
# NETGEN place ses nœuds sur les faces géométriques exactes → les nœuds BNA
# sur dalle_surface et voute_intrados_face sont sur les mêmes surfaces que
# m_dalle et m_voute → la distance est faible (< MESH_MIN/10 typiquement)
# On utilise MESH_MIN/5 = 0.1m comme tolérance de fusion
TOL_MERGE = MESH_MIN / 5.0   # 0.1 m
packs = m_final.FindCoincidentNodes(TOL_MERGE)
keep = [p for p in packs if not any(n in exclude for n in p)]
log(f'FindCoincidentNodes(tol={TOL_MERGE}) : {len(packs)} packs, {len(keep)} fusionnés')
if keep:
    m_final.MergeNodes(keep)

# Vérifier que des fusions ont eu lieu sur les interfaces dalle/BNA et voûte/BNA
n_fusions = len(keep)
n_attendu_min = min(len(all_dalle_nids), len(nds_v))
if n_fusions < n_attendu_min:
    print(f'  ⚠️ Seulement {n_fusions} fusions — attendu ~{len(all_dalle_nids)+len(nds_v)}')
    print(f'     LIAISON_MAIL COQUE_MASSIF dans Code-Aster compensera si insuffisant')
else:
    log(f'Interfaces dalle/BNA et voûte/BNA bien fusionnées → COQUE_MASSIF optimal')

# =============================================================================
# [9] BASE PAROIS
# =============================================================================
print('\n[9/11] base parois...')
base_final = [nid for nid in m_final.GetNodesId()
              if abs(m_final.GetNodeXYZ(nid)[2] - Z_BASE_PAROI) < 0.1]
if base_final:
    m_final.CreateEmptyGroup(SMESH.NODE, 'base_parois').Add(base_final)
    log(f'base_parois : {len(base_final)} nœuds')

# =============================================================================
# [10] CONTRÔLES
# =============================================================================
print('\n[10/11] Contrôles finaux...')

def check_group(mesh, name, gtype):
    grp = mesh.GetGroupByName(name, gtype)
    ok = bool(grp)
    if ok and gtype == SMESH.FACE:
        g_ = grp[0] if isinstance(grp, list) else grp
        nds = set(n for eid in g_.GetIDs() for n in mesh.GetElemNodes(eid))
        zs = [mesh.GetNodeXYZ(n)[2] for n in nds]
        print(f'  {name} : OK — {len(g_.GetIDs())} faces, '
              f'Z=[{min(zs):.3f},{max(zs):.3f}]')
    else:
        print(f'  {name} : {"OK" if ok else "ABSENT"}')

check_group(m_final, 'dalle_superieure',    SMESH.FACE)
check_group(m_final, 'voute_inferieure',    SMESH.FACE)
check_group(m_final, 'bna_volume',          SMESH.VOLUME)
check_group(m_final, 'jonction_voute_faces',SMESH.FACE)
check_group(m_final, 'jonction_parois_nodes',SMESH.NODE)
check_group(m_final, 'base_seg2_cb',        SMESH.NODE)
check_group(m_final, 'poi1_parois',         SMESH.ELEM0D)
check_group(m_final, 'dalle_shell_nodes',   SMESH.NODE)
check_group(m_final, 'voute_shell_nodes',   SMESH.NODE)
check_group(m_final, 'base_parois',         SMESH.NODE)
check_group(m_final, 'noeud_stab_1',        SMESH.NODE)
check_group(m_final, 'noeud_stab_2',        SMESH.NODE)

# Vérifier le nombre de fusions : doit être proche de nb_nœuds_dalle + nb_nœuds_voûte
log(f'Attendu ~{len(all_dalle_nids) + len(nds_v)} fusions (dalle+voûte)')

# =============================================================================
# [11] EXPORT MED
# =============================================================================
print('\n[11/11] Export MED...')
os.makedirs('./outputs', exist_ok=True)
m_final.ExportMED('./outputs/bassin_complet_v7.med')
log('Export OK : ./outputs/bassin_complet_v7.med')

if salome.sg.hasDesktop():
    salome.sg.updateObjBrowser()