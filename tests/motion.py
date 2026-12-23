"""Exercise all classes with the actual player, attachments and packed poses."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess

studio = Path(os.environ.get('STUDIO', Path.home()/'works/caanoo')).resolve()
with TemporaryDirectory(dir='build') as tmp:
    d = Path(tmp).resolve()
    for name in ['wick','layout.bin','levels.bin','rig.bin','lod.bin','nodes.bin']:
        shutil.copy(Path('build')/name,d/name)
    shutil.copytree('build/assets',d/'assets')
    src = d/'preview.dum'
    src.write_text(Path('tide.dum').read_text().replace('int main()', 'int campaignMain()')+"""
int main(){
    starter(); testRoom(); camZ=siteZ-42;
    for (int i=0; i<96; i++) {
        int clip=0; int t=i;
        if (i>=32) { clip=1; t=i-32; }
        if (i>=56) { clip=6; t=i-56; }
        if (i>=62) { clip=2; t=i-62; }
        if (i>=68) { clip=0; t=i-68; }
        if (i>=74) { clip=3; t=i-74; }
        if (i>=85) { clip=0; t=i-85; }
        int turn=1;
        if (i>=32 && i<56) turn=3;
        beginView(camX,camZ,0,chapter(),floorColor[chapter()],1);
        for (int j=0; j<3; j++) shadow(siteX+(j-1)*85,siteZ,31,-1);
        models();
        for (int j=0; j<3; j++) {
            role=j;
            poseOp(j,clip,t,0,0,-1);
            modelOp(body(j),siteX+(j-1)*85,0,siteZ,74,turn);
            int yaw=4; int size=54;
            if (j==2) yaw=0;
            if (j!=0) size=66;
            worldOp(5,0,meshList[itemRow(0)],size,yaw,0);
            if (j==0) worldOp(5,1,meshList[worn[1]],29,-3,0);
        }
        endView(); inputFrame();
    }
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',
                    *sorted(Path('scripts').glob('*.dum')),src],check=True)
    subprocess.run([d/'wick','--frames','96'],check=True,
                   env=dict(os.environ,DUMLET_CAPTURE='1',STUDIO_ES='1'))
    frames = [(d/f'frame-{i}.ppm').read_bytes() for i in range(96)]
    assert frames[32:44] == frames[44:56], 'Run loop differs on second cycle'
    for a,b in [(0,32),(32,44),(56,62),(62,68),(74,85)]:
        assert len(set(frames[a:b])) >= 4, f'Static pose at {a}'
    print('Three roles, 96 frames, matching run cycles')
    if os.environ.get('MOTION_GIF'):
        from PIL import Image
        images = [Image.open(d/f'frame-{i}.ppm').convert('RGB') for i in range(96)]
        images[0].save(os.environ['MOTION_GIF'],save_all=True,append_images=images[1:],
                       duration=50,loop=0,disposal=2)
