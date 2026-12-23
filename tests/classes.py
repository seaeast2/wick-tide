"""Probe the shipping Dumlet combat rules with controlled distances and live physics."""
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
int main() {
    starter(); sceneOpen(1,512,512);
    heroX=512; heroZ=512; putBody(-1,heroX,heroZ,0,1);
    for (int job=0; job<3; job++) {
        role=job; checkValue(maximum()); checkValue(weaponDamage(0,11));
        checkValue(speedList[itemRow(0)]); checkValue(stride[role]);
    }
    role=0; hp=100;
    defenseInput(32,32); takeHit(20);
    checkValue(hp); checkValue(charge);
    defenseInput(0,0); defenseInput(32,32); guard=0; takeHit(20);
    checkValue(hp); checkValue(parryWindow);
    defenseInput(0,0); defenseInput(34,32);
    checkValue(blocking); checkValue(sprint);
    role=1; guard=0; hp=80; harmKind=3;
    takeHit(20); checkValue(hp);
    for (int i=0; i<99; i++) defenseInput(0,0);
    guard=0; takeHit(20); checkValue(hp);
    defenseInput(0,0); guard=0; takeHit(20); checkValue(hp);
    placeTest(0,12,0); syncBodies();
    checkValue(world(0,0)%256);
    role=2;
    for (int r=1; r<=5; r++) {
        rank[0]=r;
        placeTest(0,32,0); placeTest(1,60,18); placeTest(2,60,54);
        placeTest(3,121,0); placeTest(4,-48,0); syncBodies(); attack(100);
        checkValue(arcs); checkValue(life[3]+life[4]);
    }
    addWall(0,542,542,7,7,64); syncBodies();
    attack(100); checkValue(arcs);
    starter();
    for (int k=1; k<=17; k++) {
        receive(1); checkValue(rank[1]); checkValue(weaponUnits(1)); checkValue(fused);
    }
    room=30; receive(2); checkValue(rank[2]);
    room=45; receive(2); checkValue(weaponUnits(2)); checkValue(rank[2]);
    receive(6); checkValue(rank[6]); checkValue(weapon());
    writeWords(countTest,0);
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    subprocess.run([d/'wick','--frames','1'],check=True,timeout=15)
    data=(d/'replay.sav').read_bytes()
    got=[x for x, in struct.iter_unpack('<i',data)]
    expected=[134,13,8,3,81,13,17,2,85,6,6,4,100,35,95,0,0,5,80,60,60,10]
    for arcs in [0,1,1,2,2]: expected.extend([arcs,2000])
    expected.append(1)
    for n in range(1,18):
        expected.extend([min(n,16).bit_length(),min(n,16),int(n in (2,4,8,16))])
    expected.extend([2,6,3,2,0])
    assert got==expected,(len(got),len(expected),[(i,x,y) for i,(x,y) in enumerate(zip(got,expected)) if x!=y])
    print('Class stats, parry, block, dodge, ward, melee vulnerability, fan, wall and fusion passed')
