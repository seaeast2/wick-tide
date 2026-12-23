"""Create candidate combat traces in build/, without overwriting approved fixtures."""
import lzma,os,shutil,struct,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
studio=Path(os.environ['STUDIO']).resolve()
job=int(sys.argv[1])-1
assert job in range(3)
with TemporaryDirectory(dir='build') as tmp:
    d=Path(tmp).resolve()
    for name in ['wick','layout.bin','levels.bin','rig.bin','lod.bin','nodes.bin']:
        shutil.copy(Path('build')/name,d/name)
    shutil.copytree('build/assets',d/'assets')
    if job: (d/'replay.sav').write_bytes(struct.pack('<6I',0x574b5401,0,0,0,0,0))
    src=d/'test.dum'
    frame=Path('scripts/frame.dum').read_text()
    frame=frame[:frame.index('    if (replaying()')]+frame[frame.index('    int keys=inputFrame();'):].replace('inputFrame()','recordInput()')
    src.write_text(Path('tests/pilot.dum').read_text().replace('int job=0;',f'int job={job};')+frame)
    subprocess.run([studio/'vendor/dumlet/out/dumletc','--verify-ir','--opt=2','--regalloc=linear',
                    '-o',d/'game.vm',studio/'runtime/iso/studio/studio.dum',*sorted(p for p in Path('scripts').glob('*.dum') if p.name!='frame.dum'),src,'tide.dum'],check=True)
    data=subprocess.check_output([d/'wick','--frames','1'],timeout=150)
    rows=[tuple(map(int,line.split())) for line in data.splitlines()]
    print(job,len(rows),rows[-1],flush=True)
    assert rows[-1][:4]==(-1,0,0,74) and rows[-1][-2]==2047 and rows[-1][-1]>=75 and rows[-1][10]==job
    # A retry can spawn the same boss again. Require a spawn in every room.
    assert {r[3] for j,r in enumerate(rows) if j and r[-1]>rows[j-1][-1]}==set(range(75))
    print("deaths",sum(r[1]==4 and r[2]==0 for r in rows))
    assert {1,2,3,5,6,7,8,9,10,12,13}<={r[1] for r in rows}
    assert any(r[12]==1 for r in rows)
    Path(f'build/route{job+1}.xz').write_bytes(lzma.compress(b''.join(struct.pack('<19i',*r) for r in rows)))
