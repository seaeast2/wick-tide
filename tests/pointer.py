"""Check transparency of the HUD arrow and the disc atlas on a known background."""
import os
import shutil
import subprocess
from pathlib import Path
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
    beginView(0,0,0,0,0,0);
    box(0,0,320,240,2016);
    models();
    oval(160,120,7,7,65535);
    pointer(1000,0,63488);
    pointer(-1000,0,63488);
    endView();
    inputFrame();
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    for mode,options in [('cpu',{}),('es',{'STUDIO_ES':'1'}),('stream',{'STUDIO_ES':'1','STUDIO_STREAM':'1'})]:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        result=subprocess.run([d/'wick','--frames','1'],env=dict(env,DUMLET_CAPTURE='1',**options),
                              check=True,timeout=15,stderr=subprocess.PIPE)
        if mode!='cpu': assert b'OpenGL ES' in result.stderr,result.stderr
        ppm=d/'frame-0.ppm'
        shutil.copy(ppm,Path('build')/f'pointer-{mode}.ppm')
        rgb=ppm.read_bytes().split(b'\n',3)[3]
        def pixel(x,y):
            offset=(320*y+x)*3
            return tuple(rgb[offset:offset+3])
        bg=pixel(0,0)
        assert bg[1]>240 and bg[0]==bg[2]==0
        assert min(pixel(160,120))>240
        assert all(pixel(160+x,120+y)==bg for x in (-7,7) for y in (-7,7))
        for cx in [22,298]:
            area=[pixel(x,y) for y in range(112,129) for x in range(cx-8,cx+9)]
            red=sum(r>240 and g==b==0 for r,g,b in area)
            other=sum(p!=bg for p in area)-red
            print(mode,cx,'arrow pixels',red,'unwanted pixels',other)
            assert red>10
            assert other==0
