"""Fetches what the Tbilisi scene borrows from Poly Haven (all of it CC0) and makes the font of the shop signs. Usage: assets.py   writes into $ASSETS and $FILM/tex"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import json, concurrent.futures as cf, assets as A
A.OUT = os.environ['ASSETS']; SKY = 'minedump_flats'
MATERIALS = ['bark_brown_02', 'bark_platanus', 'bitumen', 'clean_asphalt', 'cotton_jersey', 'floral_jacquard', 'gravel_floor_02', 'hessian_230', 'marble_01', 'oak_veneer_01', 'poly_wool_herringbone', 'rough_linen', 'smoked_walnut_veneer', 'terry_cloth', 'wool_boucle']
MODELS = ['anthurium_botany_01', 'antique_ceramic_vase_01', 'book_encyclopedia_set_01', 'brass_candleholders', 'brass_pan_01', 'brass_pot_01', 'brass_vase_04', 'calathea_orbifolia_01', 'ceramic_vase_02', 'ceramic_vase_03', 'ceramic_vase_04', 'dandelion_01', 'exterior_aircon_unit', 'food_apple_01', 'food_pears_asian_01', 'food_pomegranate_01', 'hamburger_buns', 'lemon', 'mantel_clock_01', 'modern_arm_chair_01', 'outdoor_table_chair_set_01', 'pachira_aquatica_01', 'planter_pot_clay', 'pot_enamel_01', 'potted_plant_01', 'potted_plant_04', 'round_spectacles', 'tea_set_01', 'vintage_cabinet_01', 'wicker_basket_01', 'wicker_basket_02', 'wine_bottles_01', 'wooden_bowl_01', 'wooden_cutting_board', 'wooden_spoon']
def sky(): f = json.loads(A.read(f'https://api.polyhaven.com/files/{SKY}')); return [(f['hdri'][r]['exr']['url'], f'{A.OUT}/hdri/{SKY}_{r}.exr') for r in ('2k', '4k')]
with cf.ThreadPoolExecutor(8) as ex:
    J = sky() + [j for l in ex.map(lambda a: A.jobs(*a), [('material', n) for n in MATERIALS] + [('model', n) for n in MODELS]) for j in l]; list(ex.map(A.save, J)); print(len(J), 'files in', A.OUT)
from fontTools.ttLib import TTFont
T = os.environ['FILM'] + '/tex'; os.makedirs(T, exist_ok=True); f = TTFont(os.path.join(HERE, '..', '..', 'site', 'public', 'fonts', 'noto-serif-georgian.woff2')); f.flavor = None; f.save(T + '/georgian.ttf')

def clear(r):
    """The evening sky was photographed over a field with trees round it. They would stand over our hills, soft and far too large: what is low in the
    sky there is filled from the sky just above it, a little brighter towards the horizon."""
    import numpy as np, OpenEXR, cv2
    out = f'{A.OUT}/hdri/minedump_clear_{r}.exr'
    if os.path.exists(out): return
    with OpenEXR.File(f'{A.OUT}/hdri/{SKY}_{r}.exr') as x: ch = x.parts[0].channels; n = list(ch); i = np.asarray(ch[n[0]].pixels, 'f4')[..., :3].copy() if len(n) == 1 else np.stack([np.asarray(ch[c].pixels, 'f4') for c in 'RGB'], -1)
    h, w = i.shape[:2]; el = 90 - (np.arange(h) + .5) / h * 180; az = (np.arange(w) + .5) / w * 360; row = lambda e: int((90 - e) / 180 * h); wrap = lambda a, k: cv2.GaussianBlur(np.concatenate([a, a, a], 1), (0, 0), k)[:, w:2 * w]
    for a0, a1, L, soft in ((298, 487, 10.8, 18), (250, 312, 15.2, 5)):
        top = wrap(i[row(L + 1.6):row(L)].mean(0, keepdims=True).astype('f4'), w / 360 * 5); ratio = (1 + .16 * np.clip(1 - el / L, 0, 1))[:, None, None]
        d = (az - a0) % 360; s = np.clip(np.minimum(d, (a1 - a0) - d) / soft, 0, 1); s[d > a1 - a0] = 0; v = np.clip((L + .8 - el) / 1.2, 0, 1) * (el > -1.5); m = (s * s * (3 - 2 * s))[None, :, None] * (v * v * (3 - 2 * v))[:, None, None]; i = i * (1 - m) + top * ratio * m
    OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': i.astype('f2')}).write(out)
for r in ('2k', '4k'): clear(r)
