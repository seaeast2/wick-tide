"""Check all human NPCs and per-tick preview rotation on both renderers."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

studio=Path(os.environ['STUDIO']).resolve()
with TemporaryDirectory(dir='build') as tmp:
    d=Path(tmp).resolve()
    for name in ['wick','layout.bin','levels.bin','rig.bin','lod.bin','nodes.bin']:
        shutil.copy(Path('build')/name,d/name)
    shutil.copytree('build/assets',d/'assets')
    src=d/'test.dum'
    src.write_text(Path('tide.dum').read_text().replace('int main()', 'int campaignMain()')+"""
int main() {
    starter();
    for (int i=0; i<3; i++) {
        sceneID=76+i;
        if (i==2) sceneID=80;
        resetRoom(0);
        for (int j=0; j<markerCount(); j++) {
            if (marker(j,0)!=5) continue;
            int x=siteX+marker(j,1); int z=siteZ+marker(j,2);
            for (int t=0; t<8; t++) {
                beginView(x,z,t*4,0,floorColor[0],1);
                models(); worldOp(3,0,0,0,0,0); endView(); inputFrame();
            }
        }
    }
    screen=12;
    for (int k=0; k<3; k++) {
        cursor=k;
        for (int n=0; n<12; n++) {
            age=n; menu(); inputFrame();
        }
    }
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    for name,mode in [('cpu','0'),('es','1')]:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        if mode=='1': env['STUDIO_ES']='1'
        subprocess.run([d/'wick','--frames','68'],env=dict(env,DUMLET_CAPTURE='1'),check=True,timeout=30)
        def crop(i,x,y,w,h):
            rgb=(d/f'frame-{i}.ppm').read_bytes().split(b'\n',3)[3]
            return b''.join(rgb[(320*r+x)*3:(320*r+x+w)*3] for r in range(y,y+h))
        for j in range(4):
            frames=[crop(j*8+i,145,89,30,30) for i in range(8)]
            print(name,j,len(set(frames)),'idle poses')
            assert len(set(frames))>=3
        for j in range(3):
            frames=[crop(32+j*12+i,29,70,80,104) for i in range(12)]
            assert len(set(frames))==12
        for i in range(68):
            shutil.copy(d/f'frame-{i}.ppm',Path('build')/f'people-{name}-{i}.ppm')
        print(name,'four human idle cycles and three moving previews passed')
