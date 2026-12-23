"""Use isolated copies. Exercise the actual campaign functions in the common player."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import struct
import subprocess

studio = Path(os.environ['STUDIO']).resolve()
def pack(words):
    return struct.pack('<%dI'%len(words),*words)

def seal(words):
    h=2166136261
    for b in pack(words):
        h=((h^b)*16777619)&0xffffffff
    return pack(words+[h])

def sample(v):
    row=[0x574b5400+v,6,52,1,0,1]
    if v==1: return pack(row)
    row.append(3+(80<<16 if v>=5 else 0))
    if v==2: return pack(row)
    row.extend([1,2,1,1,1,1,1,1,1,1,1,1,1,7,11])
    if v>=4: row.append(2)
    if v==6: row[7:13]=[16,11,9,7,3,0]
    return seal(row)

with TemporaryDirectory(dir='build') as temp:
    d=Path(temp).resolve()
    for name in ['wick','layout.bin','levels.bin','rig.bin','lod.bin','nodes.bin']:
        shutil.copy(Path('build')/name,d/name)
    shutil.copytree('build/assets',d/'assets')
    file=d/'replay.sav'
    backup=d/'replay.sav.bak'
    def compile_test(main):
        src=d/'test.dum'
        src.write_text(Path('tide.dum').read_text().replace('int main()', 'int campaignMain()')+main)
        subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                        '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(Path('scripts').glob('*.dum')),src],check=True)
    def run():
        subprocess.run([d/'wick','--frames','1'],check=True,timeout=15)
    compile_test('int main() { if (loadGame()!=0) checkpoint(); return 0; }')
    for v in range(1,7):
        file.write_bytes(sample(v))
        run()
        result=file.read_bytes()
        row=list(struct.unpack('<24I',result))
        assert seal(row[:-1])==result and backup.read_bytes()==sample(v)
        assert row[:7]==[0x574b5406,6,52,1,0,1,0 if v==1 else 3+(80<<16 if v>=5 else 0)]
        assert row[19:23]==([0,6,9,0] if v<3 else [1,7,11,2 if v>=4 else 0])
        if v>=3 and v<6: assert row[7:13]==[1,2,1,1,1,1]
        if v==6: assert result==sample(v)
    legacy=list(struct.unpack('<24I',sample(5)))
    legacy[7:13]=[5,4,3,2,1,0]
    file.write_bytes(seal(legacy[:-1]))
    run()
    assert struct.unpack('<24I',file.read_bytes())[7:13]==(16,8,4,2,1,0)
    bad_units=list(struct.unpack('<24I',sample(6)))
    bad_units[7]=17
    for source in (Path('tide.sav'),Path('tide.sav.bak')):
        if source.is_file():
            original=source.read_bytes()
            file.write_bytes(original)
            backup.unlink(missing_ok=True)
            run()
            assert backup.read_bytes()==original
            print('loaded isolated copy', source)
    for broken in (seal(bad_units[:-1]),b'x',sample(5)[:-4]+bytes(4),seal([0x574b5405,6,52,1,0,1,999<<16]+list(struct.unpack('<24I',sample(5)))[7:-1])):
        file.write_bytes(broken)
        backup.write_bytes(sample(4))
        run()
        assert backup.read_bytes()==sample(4)
        assert file.read_bytes()==seal([0x574b5406]+list(struct.unpack('<24I',sample(4)))[1:-1])
    file.write_bytes(b'x')
    backup.write_bytes(b'y')
    run()
    assert file.read_bytes()==b'x' and backup.read_bytes()==b'y'
    print('WKT1..6, weapon units, inventory, checksum, invalid scene and backup recovery passed')
    compile_test("""
int main() {
    starter(); rank[1]=2; wear(1); wear(2);
    saveSet(0,weapon());
    saveSet(1,sceneOpen(80,256,256));
    saveSet(2,gateReady());
    for (int i=0; i<markerCount(); i++) {
        if (marker(i,0)==5) {
            putBody(-1,256+marker(i,1),256+marker(i,2),-1,1);
            for (int j=0; j<12; j++) { contactBegin(); contactEnd(1); }
        }
    }
    saveSet(3,gateReady());
    writeWords(4,0);
    return 0;
}
""")
    run()
    values=struct.unpack('<4i',file.read_bytes())
    assert values==(1,2,0,1),values
    print('equipped owned weapon, refused locked item, stage 80 both actors unlocked gates')
    compile_test("""
int main() {
    starter();
    for (int k=0; k<2; k++) {
        sceneID=76+k;
        resetRoom(0);
        int points=0;
        for (int i=0; i<markerCount(); i++) {
            if (marker(i,0)==6) {
                contactBegin();
                putBody(-1,siteX+marker(i,1),siteZ+marker(i,2),-1,1);
                points=points+events();
                contactBegin(); points=points+events();
            }
        }
        saveSet(2*k,points);
        saveSet(2*k+1,projectSetting(15));
    }
    writeWords(4,0);
    return 0;
}
""")
    run()
    values=struct.unpack('<4i',file.read_bytes())
    assert values==(4,2,5,2),values
    print('stages 76 and 77 opened gate 1, granted 4 and 5 XP once')
