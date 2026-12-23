"""Check the diagonal rain in screen space, independently of combat motion."""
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
    starter(); testRoom();
    for (int i=0; i<64; i++) {
        tick=i;
        if (i<32) {
            beginView(0,0,0,0,0,0);
            box(0,0,320,240,0);
            models(); weather(); endView();
        } else battle();
        inputFrame();
    }
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    for mode,options in [('cpu',{}),('es',{'STUDIO_ES':'1'})]:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        result=subprocess.run([d/'wick','--frames','64'],env=dict(env,DUMLET_CAPTURE='1',**options),
                              check=True,timeout=45,stderr=subprocess.PIPE)
        if mode=='es': assert b'OpenGL ES' in result.stderr,result.stderr
        previous=set()
        hits=total=0
        for i in range(32):
            rgb=(d/f'frame-{i}.ppm').read_bytes().split(b'\n',3)[3]
            drops={n for n,v in enumerate(rgb[::3]) if v}
            assert drops and all(22<=n//320<=210 for n in drops)
            hits+=sum(any(n+320*speed-wind in drops for speed,wind in [(10,3),(14,4),(18,5)]) for n in previous)
            total+=len(previous)
            previous=drops
        print(mode, 'pixels following the wind', hits, '/', total)
        assert hits>total*0.65
        if mode=='es' and os.environ.get('RAIN_GIF'):
            from PIL import Image
            frames=[Image.open(d/f'frame-{i}.ppm').convert('RGB') for i in range(32,64)]
            frames[0].save(os.environ['RAIN_GIF'],save_all=True,append_images=frames[1:],duration=50,loop=0)
