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
