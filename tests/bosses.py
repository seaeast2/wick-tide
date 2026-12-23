"""Inspect new boss warnings, cast timeline and guide in the actual player."""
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
    starter(); hp=maximum();
    for (int i=0; i<3; i++) {
        room=2+3*i; screen=2; resetRoom(0);
        wave=waves()-1; spawn();
        heroX=siteX; heroZ=siteZ+8;
        camX=siteX; camZ=siteZ-37;
        putBody(-1,heroX,heroZ,firstMarker(0),1);
        delay[0]=1; angle[0]=direction(heroX-mx[0],heroZ-mz[0]);
        bossTick(0);
        saveSet(i*4,kind[0]); saveSet(i*4+1,pattern);
        battle(); inputFrame();
        for (int j=0; j<17; j++) bossTick(0);
        saveSet(i*4+2,seenAttacks);
        saveSet(i*4+3,cuts);
        battle(); inputFrame();
        screen=10; page=2; leaf=i+8; menu(); inputFrame();
    }
    writeWords(12,0);
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    for name,mode in [('cpu','0'),('es','1')]:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        if mode=='1': env['STUDIO_ES']='1'
        subprocess.run([d/'wick','--frames','9'],env=dict(env,DUMLET_CAPTURE='1'),check=True,timeout=30)
        actual=struct.unpack('<12i',(d/'replay.sav').read_bytes())
        assert actual==(9,8,256,0,10,9,768,0,11,10,1792,12),actual
        for i in range(9):
            shutil.copy(d/f'frame-{i}.ppm',Path('build')/f'boss-{name}-{i}.ppm')
        print(name,'three new bosses and their opening casts passed')
