"""Capture role selection, fusion progress and five attack ranks on CPU and ES."""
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
void placeTest(int slot,int x,int z) {
    mx[slot]=heroX+x; mz[slot]=heroZ+z;
    kind[slot]=0; life[slot]=1000; full[slot]=1000;
    putBody(slot,mx[slot],mz[slot],-1,1);
}
int main() {
    for (int job=0; job<3; job++) {
        role=job; cursor=job; starter(); screen=12; menu(); inputFrame();
        cursor=0; screen=9; setUnits(0,7); menu(); inputFrame();
        for (int level=1; level<=5; level++) {
            screen=2; room=0; wave=0; resetRoom(0); hp=maximum(); tick=12;
            heroX=siteX; heroZ=siteZ;
            camX=heroX; camZ=heroZ-16;
            putBody(-1,heroX,heroZ,firstMarker(0),1);
            int reach=32;
            if (role!=0) reach=70;
            placeTest(0,reach,-12); placeTest(1,reach+10,28);
            syncBodies(); rank[0]=level; attack(10); beam=5;
            battle(); inputFrame();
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
        subprocess.run([d/'wick','--frames','21'],env=dict(env,DUMLET_CAPTURE='1'),check=True,timeout=30)
        for j in range(3):
            frames=[]
            for i in range(7):
                src=d/f'frame-{j*7+i}.ppm'
                shutil.copy(src,Path('build')/f'weapon-{name}-{j}-{i}.ppm')
                if i>=2:
                    rgb=src.read_bytes().split(b'\n',3)[3]
                    frames.append(b''.join(rgb[(320*y+118)*3:(320*y+272)*3] for y in range(60,166)))
            assert len(set(frames))==5,(name,j)
        print(name,'three classes, five distinct attack frames')
