"""Check the live collision map and all 75 chapter sites before deployment."""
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
    for (int n=0; n<75; n++) {
        room=n; resetRoom(0);
        int cell=siteCell(n%15);
        int bad=blocked(heroX,heroZ)+blocked(exitX,exitZ);
        bad=bad+blocked(siteX+marker(leader,1),siteZ+marker(leader,2));
        for (int i=0; i<15; i++) bad=bad+blocked(cacheX(i),cacheZ(i));
        for (int k=0; k<5; k++) bad=bad+blocked(siteX+routesX[k]-160,siteZ+routesZ[k]-210);
        for (int t=0; t<=64; t++) {
            bad=bad+blocked(siteX+(exitX-siteX)*t/64,siteZ+(exitZ-siteZ)*t/64);
        }
        if (blocked(siteX+202,siteZ+202)==0) bad++;
        saveSet(2*n,cell); saveSet(2*n+1,bad);
    }
    writeWords(150,0);
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    subprocess.run([d/'wick','--frames','1'],check=True,timeout=30)
    rows=list(struct.iter_unpack('<ii',(d/'replay.sav').read_bytes()))
    assert len(rows)==75
    assert not any(bad for _,bad in rows), [(i+1,b) for i,(_,b) in enumerate(rows) if b]
    paths=set()
    for j in range(0,75,15):
        cells=tuple(c for c,_ in rows[j:j+15])
        assert sorted(cells)==list(range(15))
        assert all(abs(a%5-b%5)+abs(a//5-b//5)==1 for a,b in zip(cells,cells[1:]))
        paths.add(cells)
    assert len(paths)==5
    print('Five routes, 75 collision maps, spawn points, caches, beacons and exits passed')
