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
int main() {
    starter(); sceneOpen(1,512,512);
    heroX=512; heroZ=512; putBody(-1,heroX,heroZ,0,1);
    int n=0;
    for (int job=0; job<3; job++) { role=job;
        for (int id=0; id<6; id++) {
            rank[id]=1; wear(id);
            int row=itemRow(weapon()); int r=reachList[row];
            saveSet(n,row); saveSet(n+1,r);
            placeTest(0,r,0); placeTest(1,r+1,0);
            syncBodies(); strike=0; beam=0; attack(100);
            saveSet(n+2,life[0]); saveSet(n+3,life[1]); saveSet(n+4,strike);
            saveSet(n+5,tx-swingX);
            removeBody(0); life[0]=0; syncBodies(); strike=0; beam=0;
            attack(100);
            saveSet(n+6,life[1]); saveSet(n+7,strike+beam);
            placeTest(0,16,0); placeTest(1,22,4); placeTest(2,-24,0);
            syncBodies(); attack(100);
            saveSet(n+8,life[1]); saveSet(n+9,life[2]); saveSet(n+10,life[0]);
            removeBody(1); removeBody(2); life[1]=0; life[2]=0;
            n=n+11;
        }
    }
    addWall(0,528,512,2,48,64); syncBodies();
    for (int job=0; job<3; job++) { role=job;
        wear(0); placeTest(0,30,0); syncBodies(); attack(100);
        saveSet(n,life[0]); n++;
    }
    writeWords(n,0);
    return 0;
}
""")
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    subprocess.run([d/'wick','--frames','1'],check=True,timeout=15)
    values=struct.unpack('<201i',(d/'replay.sav').read_bytes())
    for job,ranges in enumerate([[40,36,46,32,56,28],[96,76,104,88,116,72],[120,88,112,98,136,80]]):
        for slot,r in enumerate(ranges):
            start=11*(job*6+slot)
            row,reach,hit,far,cooldown,trace,miss,retry,side,back,close=values[start:start+11]
            assert row==[0,12,18][job]+slot and reach==trace==r
            assert hit==(875 if job==2 and slot==0 else 900) and far==1000 and cooldown>0
            assert miss==1000 and retry==0 and back==1000
            assert (side<1000)==(slot in [1,2,3,4]),(row,side)
            assert close==(850 if job==0 and slot==0 else 900)
    assert values[-3:]==(1000,1000,1000)
    print('18 weapons: slot mapping, edge, edge+1, impact, secondary hits, cooldown, bonuses and walls passed')
