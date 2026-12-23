"""Replay the district route fixtures against the bytecode-only campaign."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import lzma
import os
import shutil
import struct
import subprocess

parser=argparse.ArgumentParser()
parser.add_argument('--arm',action='store_true')
parser.add_argument('--profile',type=int,choices=[1,2,3])
args=parser.parse_args()
studio=Path(os.environ.get('STUDIO',Path.home()/'works/caanoo')).resolve()
qemu=os.environ.get('QEMU_ARM') or shutil.which('qemu-arm') or studio/'build/qemu-qa/usr/bin/qemu-arm'
sysroot=studio/'build/sdk/GPH_SDK/tools/gcc-4.2.4-glibc-2.7-eabi/arm-gph-linux-gnueabi/sys-root'
endings={}
for i in ([args.profile] if args.profile else [1,2,3]):
    with TemporaryDirectory(dir='build') as tmp:
        root=Path(tmp).resolve()
        if args.arm:
            with ZipFile('dist/wick-tide.zip') as z:
                z.extractall(root)
            d=root/'GAME/wick'
            (d/'wick.gpe').chmod(0o755)
            cmd=[qemu,'-cpu','arm926','-L',sysroot,d/'wick.gpe']
        else:
            d=root/'build'
            d.mkdir()
            for name in ['wick','game.vm','layout.bin','levels.bin','rig.bin','lod.bin','nodes.bin']:
                shutil.copy(Path('build')/name,d/name)
            shutil.copytree('build/assets',d/'assets')
            cmd=[d/'wick']
        trace=root/'trace'
        payload=lzma.decompress(Path(f'tests/replays/balance/route{i}.xz').read_bytes())
        trace.write_bytes(payload)
        frames=list(struct.iter_unpack('<19i',payload))
        # Profiles two and three include the overwrite prompt.
        if i!=1:(d/'replay.sav').write_bytes(struct.pack('<6I',0x574b5401,0,0,0,0,0))
        expected=[58192,93705,55882][i-1]
        assert len(frames)==expected and frames[-1][-2:]==(2047,[75,76,76][i-1])
        assert {r[3] for j,r in enumerate(frames) if j and r[-1]>frames[j-1][-1]}==set(range(75))
        assert len(set(r[3] for r in frames))==75 and frames[-1][10]==i-1
        assert {6,7,8,9}.issubset({r[1] for r in frames})
        ending=1+sum(1 for r in frames if r[1]==6 and r[0]&8)
        assert ending==[1,2,1][i-1]
        if not args.arm: os.environ['DUMLET_CAPTURE']='1'
        p=subprocess.run(cmd+['--trace',trace],check=True,stdout=subprocess.PIPE,timeout=300)
        print(p.stdout.decode(),end='')
        assert f'matched ticks={expected} fields=18 ' in p.stdout.decode()
        if not args.arm:
            for mode,label in [(0,'title'),(9,'inventory'),(7,'ending')]:
                tick=next(j for j,r in enumerate(frames,1) if r[1]==mode)
                ppm=d/f'trace-{tick}.ppm'
                shutil.copy(ppm,Path('build')/f'{label}-{i}.ppm')
                if mode==7:
                    text=ppm.read_bytes().split(b'\n',3)[3][135*960:206*960]
                    assert len(set(text))>3
                    if ending in endings: assert endings[ending]==text
                    endings[ending]=text
        print(f'profile={i} bosses=75 attacks=7ff ending={ending}',flush=True)
if not args.arm and not args.profile: assert endings[1]!=endings[2]
