"""Check the game's English keys, then read back actual text pixels in both languages."""
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

studio=Path(os.environ['STUDIO']).resolve()
def unique(pairs):
    table=dict(pairs)
    assert len(table)==len(pairs), 'Duplicate translation key'
    return table

table=json.loads(Path('assets/localization.json').read_text(),object_pairs_hook=unique)
glyphs={chr(k):rows for k,*rows in struct.iter_unpack('<13H',Path('assets/font12.bin').read_bytes())}
ascii_font=Path('assets/glyphs.bin').read_bytes()
for key,value in table.items():
    assert key and re.search('[가-힣]',value),key
    assert all(' '<=c<='~' or c in glyphs and any(glyphs[c]) for c in value),(key,value)

# Hardware buttons, units, product names and developer benchmarks are language independent.
literal={'L','A ','Y ',' x','ms  ','T','FX ','R  CPU','ES','CPU','L  ES','EN',
         'LV ','    XP ','E','ms','CHAPTER  ','DUMLET STUDIO  /  CAANOO'}
for p in [Path('tide.dum'),*Path('scripts').glob('*.dum')]:
    if p.name=='profile.dum': continue
    for key in re.findall(r'"([^"]*)"',p.read_text()):
        if re.search('[A-Za-z]',key): assert key in table or key in literal,(p,key)

# Read the actual scene index and NPC slots so missing editor strings cannot slip through.
levels=Path('build/levels.bin').read_bytes()
magic,count,total=struct.unpack_from('<4sHH',levels)
assert magic==b'DLV3'
offset=8
pages=[]
npcs=0
for _ in range(count):
    scene,size,_,title=struct.unpack_from('<3H40s',levels,offset)
    offset+=46+88
    title=title.rstrip(b'\0').decode()
    assert title in table,title
    page=[(title,'worldOp(9,-1,0,Y,1,65535);')]
    for i in range(size):
        kind=struct.unpack_from('<H',levels,offset)[0]
        if kind==5:
            key=levels[offset+18:offset+82].split(b'\0')[0].decode()
            assert key in table,(scene,key)
            page.append((key,f'worldOp(9,{i},0,Y,1,65535);'))
            npcs+=1
        offset+=92
    if len(page)>1: pages.append((scene,page))
print(count,'stage titles,',npcs,'NPC lines,',len(glyphs),'Hangul glyphs')
script=Path('scripts/text.dum').read_text()
lines=[]
for name in ['story','logbook','finalLines','tactics']:
    block=script.split('string[] '+name+' =',1)[1].split('};',1)[0]
    for index,key in enumerate(re.findall(r'"([^"]*)"',block)):
        if key: lines.append((key,f'center(Y,1,65535,{name}[{index}]);'))
for i in range(1,6):
    lines.append((f'CHAPTER  {i} / 5',f'center(Y,1,65535,"CHAPTER  "+{i}+" / 5");'))
for i in range(0,len(lines),12): pages.append((1,lines[i:i+12]))

def bitmap(msg):
    width=sum(6 if c.isascii() else 12 for c in msg)
    assert width<=320,msg
    x=160-width//2
    bits=set()
    for c in msg:
        if c.isascii():
            start=(ord(c)-32)*11
            rows=ascii_font[start:start+11]
            w=6
        else:
            rows=glyphs[c]
            w=12
        for y,row in enumerate(rows):
            for bit in range(w):
                if row&(1<<bit): bits.add((x+bit,y+int(w==6)))
        x+=w
    return bits

with TemporaryDirectory(dir='build') as tmp:
    d=Path(tmp).resolve()
    for name in ['wick','layout.bin','levels.bin','rig.bin','lod.bin','nodes.bin']:
        shutil.copy(Path('build')/name,d/name)
    shutil.copytree('build/assets',d/'assets')
    source=['int cursor;','int main() {','for (int lang=0; lang<2; lang++) {',
            'if (configuration(5,0,0)!=lang) configuration(5,1,1);']
    for scene,page in pages:
        source.extend([f'sceneOpen({scene},256,256);','beginView(0,0,0,0,0,0);','models();'])
        for j,(_,command) in enumerate(page):
            source.append(command.replace(',Y,',f',{5+j*18},').replace('(Y,',f'({5+j*18},'))
        source.extend(['endView();','inputFrame();'])
    source.append('} return 0; }')
    test=d/'lang.dum'
    test.write_text('\n'.join(source))
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum','scripts/text.dum',test],check=True)
    for mode in ['cpu','es']:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        if mode=='es': env['STUDIO_ES']='1'
        p=subprocess.run([d/'wick','--frames',str(len(pages)*2)],check=True,timeout=45,
                         env=dict(env,DUMLET_CAPTURE='1'),stderr=subprocess.PIPE)
        if mode=='es': assert b'OpenGL ES' in p.stderr,p.stderr
        for lang in range(2):
            for i,(scene,page) in enumerate(pages):
                ppm=d/f'frame-{i+lang*len(pages)}.ppm'
                rgb=ppm.read_bytes().split(b'\n',3)[3]
                for j,(key,_) in enumerate(page):
                    expected=bitmap(table[key] if lang else key)
                    actual={(x,y) for x in range(320) for y in range(12)
                            if rgb[3*(320*(4+18*j+y)+x)]>127}
                    assert actual==expected,(mode,lang,scene,key,len(actual^expected))
        print(mode,'English and Korean text pixels matched')
