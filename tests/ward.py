"""Exercise the actual wave transitions, collision slots and translucent panel renderer."""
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
void clearWaveForTest() {
    for (int k=0; k<8; k++) { life[k]=0; removeBody(k); }
    fight(0,0);
}
int main(){
    starter(); screen=2; room=7; wave=0; hp=100;
    resetRoom(0); spawn();
    int n=0;
    for (int j=0; j<4; j++) {
        int dx=0; int dz=0; int key=1;
        if (j==0) dx=-1;
        if (j==1) { dx=1; key=2; }
        if (j==2) { dz=-1; key=4; }
        if (j==3) { dz=1; key=8; }
        heroX=siteX+dx*192; heroZ=siteZ+dz*192;
        putBody(-1,heroX,heroZ,firstMarker(0),1);
        camX=heroX; camZ=heroZ-16;
        dash=0; guard=100;
        fight(key+32,32);
        for (int k=0; k<8; k++) fight(key,0);
        saveSet(n,(heroX-siteX)*dx+(heroZ-siteZ)*dz); n++;
        slide(-1,dx*128,dz*128);
        saveSet(n,(bodyX(-1)-siteX)*dx+(bodyZ(-1)-siteZ)*dz); n++;
    }
    heroX=siteX; heroZ=siteZ-150; camX=siteX; camZ=heroZ-16;
    putBody(-1,heroX,heroZ,firstMarker(0),1);
    battle(); inputFrame();
    while (wave<waves()) {
        clearWaveForTest();
        saveSet(n,warded*10+blocked(siteX+232,siteZ)); n++;
    }
    saveSet(n,blocked(siteX+210,siteZ+210)); n++;
    slide(-1,0,-150);
    saveSet(n,siteZ-bodyZ(-1)); n++;
    wave=0; resetRoom(0); spawn();
    saveSet(n,blocked(siteX+232,siteZ)); n++;
    writeWords(n,0);
    for (int j=0; j<3; j++) {
        heroX=siteX; heroZ=siteZ-150;
        if (j==1) { heroX=siteX+148; heroZ=siteZ; }
        if (j==2) { heroZ=siteZ+144; }
        camX=heroX; camZ=heroZ-16; tick=90;
        battle(); inputFrame();
        openField(); battle(); inputFrame(); sealField();
    }
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    for mode,options in [('cpu',{}),('es',{'STUDIO_ES':'1'}),('stream',{'STUDIO_ES':'1','STUDIO_STREAM':'1'})]:
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDIO_')}
        subprocess.run([d/'wick','--frames','7'],env=dict(env,DUMLET_CAPTURE='1',**options),check=True,timeout=20)
        values=struct.unpack('<15i',(d/'replay.sav').read_bytes())
        print(mode,values,flush=True)
        assert values==(226,)*8+(11,11,11,0,1,300,1)
        for i in range(1,7,2):
            a,b=[(d/f'frame-{j}.ppm').read_bytes().split(b'\n',3)[3] for j in [i,i+1]]
            changed=sum(a[j:j+3]!=b[j:j+3] for j in range(20*960,219*960,3))
            print(mode,i,changed,flush=True)
            assert changed>500
            if mode=='es':
                shutil.copy(d/f'frame-{i}.ppm',Path('build')/f'ward-{i}.ppm')
