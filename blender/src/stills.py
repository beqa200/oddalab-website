"""The single pictures of the page: the first screen, the page standing still, the second page, link previews.
Usage: stills.py <out folder> <wide|tall exr dir> <frames.json> <name=keyframe,...> [suffix]"""
import sys, os, json, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from finish import one
from post import view
from PIL import Image
if __name__ == '__main__':
    out, src, fr, want = sys.argv[1:5]; end = sys.argv[5] if len(sys.argv) > 5 else ''; F = {f['name']: f for f in json.load(open(fr))}; cpu = view('AgX - High Contrast'); os.makedirs(out, exist_ok=True)
    for p in want.split(','):
        n, k = p.split('=')
        if os.path.exists(f'{src}/{k}.exr'): Image.fromarray(one(F[k], src, cpu)[0]).save(f'{out}/{n}{end}.jpg', quality=80, optimize=True, progressive=True, subsampling=0); print(n, os.path.getsize(f'{out}/{n}{end}.jpg') // 1000, 'kB')
        else: print(n, 'missing')
