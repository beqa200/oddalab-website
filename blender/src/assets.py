"""Downloads what the scene borrows from Poly Haven (all of it CC0): skies, materials, plants and small things.
Usage: assets.py   writes into ../assets (or $ASSETS), and skips what is already there"""
import os, json, urllib.request, concurrent.futures as cf
OUT = os.environ.get('ASSETS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/assets')
SKIES = ['belfast_sunset_puresky']                       # called belfast in the scene
MATERIALS = ['bark_platanus', 'bark_brown_02', 'brick_wall_10', 'brick_wall_12', 'brick_wall_13', 'brown_leather', 'brushed_concrete_04', 'clean_asphalt', 'concrete_wall_006', 'forrest_ground_01', 'herringbone_parquet', 'leafy_grass', 'oak_veneer_01', 'smoked_walnut_veneer']
MODELS = ['dandelion_01', 'food_pomegranate_01', 'jug_01', 'wine_bottles_01', 'standing_picture_frame_01', 'hanging_picture_frame_01', 'wicker_basket_01', 'planter_pot_clay', 'celandine_01', 'vintage_cabinet_01', 'book_encyclopedia_set_01', 'boulder_01', 'cement_bag', 'ceramic_vase_01', 'fern_02', 'industrial_pastic_container', 'island_tree_01', 'island_tree_02', 'jacaranda_tree', 'lemon', 'mid_century_lounge_chair', 'modern_arm_chair_01', 'namaqualand_boulder_02', 'namaqualand_boulder_05', 'pachira_aquatica_01', 'plastic_broom', 'searsia_burchellii', 'searsia_lucida', 'tree_small_02', 'wild_rooibos_bush', 'wooden_bowl_01', 'wooden_cutting_board', 'wooden_ladder_02']
def read(url):
    for n in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'scene-asset-fetcher/1.0'}), timeout=120).read()
        except Exception as e: err = e
    raise err
def save(job):
    url, path = job
    if os.path.exists(path) and os.path.getsize(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(read(url))
def jobs(kind, name):
    f = json.loads(read(f'https://api.polyhaven.com/files/{name}')); at = lambda d, r: d.get(r) or d[sorted(d)[0]]
    if kind == 'sky': return [(f['hdri'][r]['exr']['url'], f'{OUT}/hdri/{name.split("_")[0]}_{r}.exr') for r in ('2k', '8k')]
    if kind == 'material': return [(at(f[m], '2k')['jpg']['url'], f'{OUT}/tex/{name}_{s}.jpg') for m, s in (('Diffuse', 'd'), ('nor_gl', 'n'), ('Rough', 'r'), ('Displacement', 'h')) if m in f]
    e = at(f['blend'], '1k')['blend']; return [(e['url'], f'{OUT}/models/{name}/{name}.blend')] + [(i['url'], f'{OUT}/models/{name}/{p}') for p, i in (e.get('include') or {}).items()]
if __name__ == '__main__':
    with cf.ThreadPoolExecutor(8) as ex:
        J = [j for l in ex.map(lambda a: jobs(*a), [('sky', n) for n in SKIES] + [('material', n) for n in MATERIALS] + [('model', n) for n in MODELS]) for j in l]; list(ex.map(save, J)); print(len(J), 'files in', OUT)
