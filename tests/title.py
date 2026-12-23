"""Verify full-screen artwork, cached reuse, language changes and menu transitions."""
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
    starter();
    for (int i=0; i<5; i++) {
        screen=0; age=9; cursor=0;
        if (i==2) screen=12;
        if (i==4) configuration(5,1,1);
        menu(); inputFrame();
    }
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    for mode,options in [('cpu',{}),('es',{'STUDIO_ES':'1'}),('stream',{'STUDIO_ES':'1','STUDIO_STREAM':'1'})]:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        result=subprocess.run([d/'wick','--frames','5'],env=dict(env,DUMLET_CAPTURE='1',**options),
                              check=True,timeout=15,stderr=subprocess.PIPE)
        if mode!='cpu': assert b'OpenGL ES' in result.stderr,result.stderr
        frames=[(d/f'frame-{i}.ppm').read_bytes().split(b'\n',3)[3] for i in range(5)]
        a,b,select,c,en=frames
        assert a==b==c and a!=select
        assert a[15*960:62*960]==en[15*960:62*960]
        assert a[176*960:222*960]!=en[176*960:222*960]
        assert len(set(a[15*960:62*960:3]))>24
        for lang,i in [('ko',0),('en',4)]:
            shutil.copy(d/f'frame-{i}.ppm',Path('build')/f'title-{mode}-{lang}.ppm')
        print(mode,'title cache and languages passed')
    index=d/'assets/glyphs.bin'
    index.write_bytes(index.read_bytes()[:-1])
    assert subprocess.run([d/'wick','--validate'],stderr=subprocess.PIPE).returncode==2
