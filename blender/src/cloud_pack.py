"""Packs the pictures of the flight through the clouds for the page: the first 48 without, the others with transparency.
Usage: cloud_pack.py <png dir> <out dir> [first picture in a larger size] [q=48]"""
import sys, os, glob; from PIL import Image; from concurrent.futures import ThreadPoolExecutor
src, out = sys.argv[1:3]; big = next((a for a in sys.argv[3:] if a.endswith('.png')), None); q = int(next((a[2:] for a in sys.argv[3:] if a.startswith('q=')), 48)); os.makedirs(out, exist_ok=True)
def go(f):
    n = os.path.basename(f)[:2]; im = Image.open(f); im = im.convert('RGBA' if int(n) >= 48 else 'RGB'); im.save(f'{out}/{n}.avif', quality=q, speed=5); return os.path.getsize(f'{out}/{n}.avif')
with ThreadPoolExecutor(3) as ex: S = list(ex.map(go, sorted(glob.glob(f'{src}/[0-9][0-9].png'))))
Image.open(big or f'{src}/00.png').convert('RGB').save(f'{out}/first.avif', quality=58, speed=4); print(len(S), 'pictures', sum(S) // 1000, 'kB, the first', os.path.getsize(f'{out}/first.avif') // 1000, 'kB')
