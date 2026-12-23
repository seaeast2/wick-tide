"""Bake a small, flat shaded model bank from checksum-verified GAssetVault runtime packs."""
from pathlib import Path
import hashlib,sys,struct,json,io
import numpy as np
from PIL import Image,ImageFont,ImageDraw
cache=Path(sys.argv[1])
manifest=json.loads((cache/'manifest.json').read_text())
def load(pack,name):
    data=(cache/(name+'.glb')).read_bytes()
    if hashlib.sha256(data).hexdigest()!=manifest[name]['sha256']:raise ValueError(name)
    size=int.from_bytes(data[12:16],'little')
    return json.loads(data[20:20+size]),data[28+size:]
def bake(doc,ids,grid,bow=0):
    j,b=doc
    def view(i):
        v=j['bufferViews'][i]; st=v.get('byteOffset',0)
        return b[st:st+v['byteLength']]
    def get(i):
        a=j['accessors'][i]
        return np.frombuffer(view(a['bufferView']),{5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],offset=a.get('byteOffset',0)).reshape(a['count'],-1)
    im=np.array(Image.open(io.BytesIO(view(j['images'][0]['bufferView']))).convert('RGB'))
    verts=[];cols=[]
    for mid in ids:
        for p in j['meshes'][mid]['primitives']:
            idx=get(p['indices']).reshape(-1,3)
            pos=get(p['attributes']['POSITION'])[idx]
            if doc is not chars: pos=pos[:,:,[0,2,1]]*[1,-1,1]
            uv=get(p['attributes']['TEXCOORD_0'])[idx].mean(axis=1)%1
            cols.append(im[(uv[:,1]*len(im)).astype(int)%len(im),(uv[:,0]*im.shape[1]).astype(int)%im.shape[1]])
            verts.append(pos)
    v=np.concatenate(verts)
    lo=v.min((0,1)); hi=v.max((0,1))
    v=(v-[(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2])/max(hi[1]-lo[1],(hi[0]-lo[0])/2.4,(hi[2]-lo[2])/2.4)
    if bow:
        # Unique limb profiles for the five upgraded bows. Preserve the grip.
        end=np.abs(2*v[:,:,1]-1)
        v[:,:,0]*=[1,1.2,1.4,1.9,1.1,1.3][bow]
        v[:,:,2]*=[1,1.6,1.25,1.9,1.1,1.5][bow]
        v[:,:,2]+=[0,.05,-.05,.04,.10,-.07][bow]*np.sin(end*np.pi*2)
        v[:,:,1]=(v[:,:,1]-.5)*[1,.9,1,.86,1.15,.93][bow]+.5
    normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    light=normals@[-.48,.8,.32]/np.maximum(np.linalg.norm(normals,axis=1),1e-7)
    colors=np.clip(np.concatenate(cols)*(0.82+0.39*light[:,None])+6,0,255).astype(int)
    if bow:
        tints=[(),(120,203,151),(90,197,255),(252,106,53),(178,125,238),(255,213,95)]
        tip=np.abs(2*v[:,:,1].mean(axis=1)-1)>.74
        colors=np.clip(np.array(tints[bow])*(.76+.32*light[:,None]),0,255).astype(int)
        colors[tip]=[243,241,208]
    # Lower outstretched arms to a relaxed combat pose.
    if doc is chars:
        arm=np.maximum(0,np.abs(v[:,:,0])-.18)
        v[:,:,1]-=arm*.64
        v[:,:,0]-=np.sign(v[:,:,0])*arm*.44
    pts,tri=np.unique(np.rint(v.reshape(-1,3)*grid).astype(int),axis=0,return_inverse=True)
    tri=tri.reshape(-1,3)
    _,keep=np.unique(np.sort(tri,axis=1),axis=0,return_index=True)
    tri=tri[keep]; colors=colors[keep]
    good=(np.diff(np.sort(tri,axis=1),axis=1)>0).all(1)
    c=colors[good]; packed=(c[:,0]>>3)*2048+(c[:,1]>>2)*32+(c[:,2]>>3)
    assert 0<len(pts)<=4096 and 0<len(c)<=8192, (len(pts),len(c))
    print(len(pts),len(c))
    return struct.pack('<HH',len(pts),len(c))+np.rint(pts*128/grid).astype('<i2').tobytes()+np.column_stack([tri[good],packed]).astype('<u2').tobytes()
chars=load(33,'Characters')
from palette import models
buf = bytearray()
# Preserve all character silhouettes at the native Q7 coordinate precision.
for i in [10,6,7,9,27,12,18,29,26,32]:
    buf.extend(bake(chars,[i],128))
for idx,(pack,name,grid) in enumerate(models,10):
    print(idx,name,end=" ")
    doc=load(pack,name)
    buf.extend(bake(doc,range(len(doc[0]['meshes'])),grid))
for i in (28,25):
    buf.extend(bake(chars,[i],128))
bow=load(33,'Prop_Bow_01')
for i in range(1,6):
    buf.extend(bake(bow,range(len(bow[0]['meshes'])),36,bow=i))
from palette import district_models
for idx,(pack,name,grid) in enumerate(district_models,53):
    print(idx,name,end=" ")
    doc=load(pack,name)
    buf.extend(bake(doc,range(len(doc[0]['meshes'])),grid))
# 64..66 Goblin Chief, Skeleton Knight, Samurai Warrior.
for i in (4,14,44):
    buf.extend(bake(chars,[i],128))
# 67..70 Villager, shopkeeper and two human guards.
for i in (0,1,30,31):
    buf.extend(bake(chars,[i],128))
Path("assets/tide.mesh").write_bytes(buf)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',10)
with open('assets/glyphs.bin','wb') as f:
    for i in range(32,127):
        im=Image.new('1',(6,11))
        ImageDraw.Draw(im).text((0,-1),chr(i),font=font,fill=1)
        f.write(bytes(sum(bool(im.getpixel((x,y)))<<x for x in range(6)) for y in range(11)))
