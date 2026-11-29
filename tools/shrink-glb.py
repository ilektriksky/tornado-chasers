#!/usr/bin/env python3
# Shrink a Meshy GLB for the web (macOS: uses sips).
# usage: python3 tools/shrink-glb.py models/src/big.glb models/big.glb [maxpx=1024]
# Every embedded image over 150 KB is resized to maxpx (metal/roughness maps to half that) and saved as JPEG
# (PNG kept for base colours with alpha), then the GLB is repacked. Geometry is untouched.

import json,struct,sys,subprocess,os
import tempfile
src,dst=sys.argv[1],sys.argv[2];mx=int(sys.argv[3]) if len(sys.argv)>3 else 1024;wd=tempfile.mkdtemp()
b=open(src,'rb').read();l=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+l]);o=20+l+8
binlen=struct.unpack('<I',b[20+l:24+l])[0];binc=b[o:o+binlen]
roles={}
for m in j.get('materials',[]):
  for k,v in [('base',m.get('pbrMetallicRoughness',{}).get('baseColorTexture')),('mr',m.get('pbrMetallicRoughness',{}).get('metallicRoughnessTexture')),('normal',m.get('normalTexture'))]:
    if v:roles.setdefault(j['textures'][v['index']]['source'],k)
repl={}
for i,im in enumerate(j['images']):
  bv=j['bufferViews'][im['bufferView']];d=binc[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
  if len(d)<150_000:continue
  png=d[:4]==b'\x89PNG';alpha=png and d[25] in (4,6) and roles.get(i)=='base'
  size=mx//2 if roles.get(i)=='mr' else mx
  fi=os.path.join(wd,f'i{i}.'+('png' if png else 'jpg'));open(fi,'wb').write(d)
  fo=os.path.join(wd,f'o{i}.'+('png' if alpha else 'jpg'))
  subprocess.run(['sips','-Z',str(size),'-s','format','png' if alpha else 'jpeg']+([] if alpha else ['-s','formatOptions','85'])+[fi,'--out',fo],check=True,capture_output=True)
  nd=open(fo,'rb').read()
  if len(nd)<len(d):repl[im['bufferView']]=nd;im['mimeType']='image/png' if alpha else 'image/jpeg'
out=bytearray()
for i,bv in enumerate(j['bufferViews']):
  d=repl.get(i) or binc[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
  while len(out)%4:out.append(0)
  bv['byteOffset']=len(out);bv['byteLength']=len(d);out+=d
while len(out)%4:out.append(0)
j['buffers'][0]['byteLength']=len(out)
js=json.dumps(j,separators=(',',':')).encode()
while len(js)%4:js+=b' '
with open(dst,'wb') as f:
  f.write(struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(out)));f.write(struct.pack('<I4s',len(js),b'JSON'));f.write(js)
  f.write(struct.pack('<I4s',len(out),b'BIN\x00'));f.write(out)
print(dst,len(b)//1024,'->',(12+8+len(js)+8+len(out))//1024,'KB')
