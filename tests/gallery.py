"""Capture the first plaza and final encounter of every chapter in OpenGL ES."""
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
    starter(); screen=2;
    for (int j=0; j<5; j++) {
        room=j*15; wave=0; resetRoom(0); tick=16; battle(); inputFrame();
        room=j*15+14; resetRoom(0); wave=waves()-1; spawn(); tick=65; camZ=siteZ-42;
        battle(); inputFrame();
    }
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    subprocess.run([d/'wick','--frames','10'],env=dict(os.environ,DUMLET_CAPTURE='1',STUDIO_ES='1'),check=True)
    from PIL import Image
    sheet=Image.new('RGB',(644,1216))
    for i in range(10):
        sheet.paste(Image.open(d/f'frame-{i}.ppm'),(i%2*324,i//2*244))
    sheet.save('build/chapters.png')
