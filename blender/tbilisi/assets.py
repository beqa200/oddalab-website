"""Fetches what the Tbilisi scene borrows from Poly Haven (all of it CC0) and makes the font of the shop signs. Usage: assets.py   writes into $ASSETS and $FILM/tex"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import json, concurrent.futures as cf, assets as A
A.OUT = os.environ['ASSETS']; SKY = 'minedump_flats'
MATERIALS = ['bark_brown_02', 'bark_platanus', 'clean_asphalt', 'marble_01', 'oak_veneer_01', 'smoked_walnut_veneer']; MODELS = ['dandelion_01', 'food_pomegranate_01', 'modern_arm_chair_01', 'outdoor_table_chair_set_01', 'potted_plant_01', 'vintage_cabinet_01']
def sky(): f = json.loads(A.read(f'https://api.polyhaven.com/files/{SKY}')); return [(f['hdri'][r]['exr']['url'], f'{A.OUT}/hdri/{SKY}_{r}.exr') for r in ('2k', '4k')]
with cf.ThreadPoolExecutor(8) as ex:
    J = sky() + [j for l in ex.map(lambda a: A.jobs(*a), [('material', n) for n in MATERIALS] + [('model', n) for n in MODELS]) for j in l]; list(ex.map(A.save, J)); print(len(J), 'files in', A.OUT)
from fontTools.ttLib import TTFont
T = os.environ['FILM'] + '/tex'; os.makedirs(T, exist_ok=True); f = TTFont(os.path.join(HERE, '..', '..', 'site', 'public', 'fonts', 'noto-serif-georgian.woff2')); f.flavor = None; f.save(T + '/georgian.ttf')
