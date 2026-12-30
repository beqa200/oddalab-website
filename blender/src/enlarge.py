"""Makes a generated clip larger and crisper with the free model realesr-general-x4v3 (BSD-3, github.com/xinntao/Real-ESRGAN, release v0.2.5.0).
Usage: enlarge.py <clip.mp4> <out dir> <realesr-general-x4v3.pth> <realesr-general-wdn-x4v3.pth>   (needs: pip install openvino onnx opencv-python-headless)
Writes 000.png, 001.png, ... at 2880 x 1620. About 5 s for each picture on four cores."""
import zipfile, pickle, collections, sys, os, cv2, numpy as np, onnx, openvino as ov
from concurrent.futures import ThreadPoolExecutor
from onnx import helper as H, TensorProto as T, numpy_helper as N
clip, out, clean, soft = sys.argv[1:5]; MIX = 0.5                               # 1: takes away all grain, 0: keeps it

def load(path):                                                                 # only the numbers are read; nothing stored in the file is run
    z = zipfile.ZipFile(path); root = z.namelist()[0].split('/')[0]
    def rebuild(st, off, size, stride, *a): return st[off:off + (int(np.prod(size)) if size else 1)].reshape(size).copy()
    class U(pickle.Unpickler):
        def find_class(s, m, n): return {('torch._utils', '_rebuild_tensor_v2'): rebuild, ('collections', 'OrderedDict'): collections.OrderedDict, ('torch', 'FloatStorage'): 'f4'}[(m, n)]
        def persistent_load(s, i): return np.frombuffer(z.read(f'{root}/data/{i[2]}'), i[1]).astype('f4')
    d = U(z.open(f'{root}/data.pkl')).load(); return d.get('params_ema') or d.get('params') or d
def network():
    a, b = load(clean), load(soft); W = {k: a[k] * MIX + b[k] * (1 - MIX) for k in a}; nodes, init, x = [], [], 'x'
    for i in sorted({int(k.split('.')[1]) for k in W}):
        w = W[f'body.{i}.weight']; init.append(N.from_array(w if w.ndim == 4 else w.reshape(-1, 1, 1), f'w{i}'))
        if w.ndim == 4: init.append(N.from_array(W[f'body.{i}.bias'], f'b{i}')); nodes.append(H.make_node('Conv', [x, f'w{i}', f'b{i}'], [f'y{i}'], pads=[1] * 4, kernel_shape=[3, 3]))
        else: nodes.append(H.make_node('PRelu', [x, f'w{i}'], [f'y{i}']))
        x = f'y{i}'
    init.append(N.from_array(np.array([1, 1, 4, 4], 'f4'), 'sc')); nodes += [H.make_node('DepthToSpace', [x], ['p'], blocksize=4, mode='CRD'), H.make_node('Resize', ['x', '', 'sc'], ['n'], mode='nearest', nearest_mode='floor', coordinate_transformation_mode='asymmetric'), H.make_node('Add', ['p', 'n'], ['out'])]
    V = lambda n: H.make_tensor_value_info(n, T.FLOAT, [1, 3, None, None]); m = H.make_model(H.make_graph(nodes, 'sr', [V('x')], [V('out')], init), opset_imports=[H.make_opsetid('', 17)]); m.ir_version = 9; return m.SerializeToString()

core = ov.Core(); net = core.compile_model(core.read_model(network(), b''), 'CPU', {'PERFORMANCE_HINT': 'LATENCY'}); os.makedirs(out, exist_ok=True); c = cv2.VideoCapture(clip); i = 0; jobs = []
def keep(i, a): cv2.imwrite(f'{out}/{i:03d}.png', (np.clip(cv2.resize(a.transpose(1, 2, 0), (2880, 1620), interpolation=cv2.INTER_AREA)[..., ::-1], 0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1])
with ThreadPoolExecutor(1) as pool:
    while True:
        ok, f = c.read()
        if not ok: break
        jobs.append(pool.submit(keep, i, net(f[..., ::-1].transpose(2, 0, 1)[None].astype('f4') / 255)[0][0].copy())); [j.result() for j in jobs[:-1]]; jobs = jobs[-1:]; i += 1
print(i, 'pictures')
