"""Make the night window masks (textures/win-<key>.png) from the building models' texture atlases.

A pixel counts as window glass if it is grey or blue-grey and fairly dark; only small, roughly rectangular
patches are kept, so roofs and walls don't glow. Check the result in game at night, then tweak P below.
Needs Pillow, numpy and scipy:  python3 tools/window-masks.py [key ...]
"""
import io, json, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

MODELS = {'storeBuff': 'buff-brick-storefront', 'storeDark': 'dark-brick-storefront', 'storeRed': 'red-brick-storefront',
          'officeBrick': 'office-brick', 'farmhouse': 'farmhouse', 'school': 'school', 'church': 'church', 'fireStation': 'fire-station'}
D = (35, 125, 28, 8, 5000, .65)  # brightness low/high, max colour spread, patch area min/max (pixels at 512), min fill of its box
P = {k: D for k in MODELS}
P['farmhouse'] = (5, 90, 40, 4, 1500, .5)


def atlas(name):
    b = open(f'models/{name}.glb', 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bin0 = 20 + jl + 8
    t = j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']
    bv = j['bufferViews'][j['images'][j['textures'][t['index']]['source']]['bufferView']]
    o = bin0 + bv.get('byteOffset', 0)
    return Image.open(io.BytesIO(b[o:o + bv['byteLength']])).convert('RGB')


def run(k):
    lo, hi, sm, amin, amax, fill = P[k]
    im = np.asarray(atlas(MODELS[k])).astype(float); S = im.shape[0]; sc = (S / 512) ** 2
    r, b = im[..., 0], im[..., 2]; L = .3 * r + .59 * im[..., 1] + .11 * b; sat = im.max(-1) - im.min(-1)
    c = nd.binary_opening((L > lo) & (L < hi) & (sat < sm) & (b >= r - 6), iterations=1)
    lab, _ = nd.label(c); m = np.zeros_like(c)
    for i, sl in enumerate(nd.find_objects(lab)):
        reg = lab[sl] == i + 1; a = reg.sum(); h, w = reg.shape
        if amin * sc <= a <= amax * sc and a / (h * w) >= fill and max(h, w) / max(1, min(h, w)) <= 6:
            m[sl] |= reg
    m = nd.binary_dilation(m, iterations=1)
    Image.fromarray((m * 255).astype(np.uint8)).resize((min(S, 512),) * 2, Image.BILINEAR).save(f'textures/win-{k}.png')
    print(k, int(m.sum()), 'window pixels')


for k in sys.argv[1:] or MODELS:
    run(k)
