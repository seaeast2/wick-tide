"""Ranged survivability, shot movement, identity, resistance and bypass rules."""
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
    kind[slot]=0; life[slot]=1000;
    putBody(slot,mx[slot],mz[slot],-1,1);
}
int countTest;
void checkValue(int value) { saveSet(countTest,value); countTest++; }
void impactTest(int color) {
    int i=emitShot(heroX-11,heroZ,21,0,4);
    if (color>0) styleShot(i,color,elementColor[color],65535);
    int result=world(0,0);
    takeHit(result%256);
}
int main() {
    sceneOpen(1,512,512); heroX=512; heroZ=512;
    putBody(-1,heroX,heroZ,0,1); syncBodies();
    for (int r=0; r<3; r++) {
        role=r; starter();
        for (int j=0; j<6; j++) {
            rank[j]=1; checkValue(weaponDamage(j,100));
        }
    }
    for (int e=0; e<5; e++) {
        room=e*15; xp=e*180; coat=e*2; starter(); supplyDefense();
        clearShots(); shotSequence=0;
        int count=0;
        for (int n=0; n<5; n++) {
            fire(450,512,4);
            if (shotValue(n,5)==e && e!=0) count++;
        }
        checkValue(shotValue(0,3)); checkValue(count);
        clearShots();
        for (int job=1; job<=2; job++) {
            role=job; starter(); supplyDefense();
            if (e>0) wear(resistItem[e]);
            hp=maximum(); int hits=0;
            while (hp>0 && hits<5) {
                guard=0; placeTest(0,12,0); syncBodies();
                takeHit(world(0,0)%256); hits++;
            }
            checkValue(hits);
            life[0]=0; removeBody(0); syncBodies();
            hp=maximum(); hits=0;
            while (hp>0 && hits<5) {
                guard=0; impactTest(e); hits++;
            }
            checkValue(hits);
        }
        if (e>0) {
            for (int job=0; job<3; job++) {
                role=job; starter(); supplyDefense(); guard=12; hp=maximum();
                blocking=0; parryWindow=0; shieldDelay=0;
                if (job==0) { blocking=1; parryWindow=4; }
                impactTest(e); checkValue(hp);
                blocking=0; guard=0; rank[0]=e+1; hp=maximum();
                impactTest(e); checkValue(fatalColor);
                rank[0]=1; hp=maximum(); guard=6; dashFrames=4;
                impactTest(e); checkValue(hp-maximum()); dashFrames=0;
            }
        }
    }
    clearShots(); styleShot(emitShot(501,512,21,0,2),3,1,2);
    emitShot(501,512,21,0,2); checkValue(stepShots()); checkValue(shotHits());
    emitShot(501,512,21,0,2); stepShots(); checkValue(shotHits());
    addWall(0,530,512,2,48,64); syncBodies();
    styleShot(emitShot(540,512,-160,0,3),4,1,2);
    checkValue(stepShots()); checkValue(shotHits());
    writeWords(countTest,0);
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    subprocess.run([d/'wick','--frames','1'],check=True,timeout=15)
    data=(d/'replay.sav').read_bytes()
    got=[x for x, in struct.iter_unpack('<i',data)]
    assert got[:6]==got[6:12] and got[0]==115
    expected=got[:18]
    for e in range(5):
        expected.extend([13+e*2,e,1,2,2,3])
        if e: expected.extend([0]*9)
    expected.extend([2,9,1,0,0])
    assert got==expected,[(i,x,y) for i,(x,y) in enumerate(zip(got,expected)) if x!=y]
    print('Five chapters, ranged hit counts, armor, rank, parry bypass, dash, mixed hits and wall passed')
