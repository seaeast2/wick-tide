"""A single boss angle must affect only the campaign VM."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import os
import shutil
import subprocess

studio=Path(os.environ['STUDIO']).resolve()
with TemporaryDirectory(dir='build') as tmp:
    root=Path(tmp).resolve()
    for item in ['Makefile','project.godot','project.json','tide.dum','scripts','actors','levels',
                 'caanoo','assets','models','rigs','quay.tscn','FONT-LICENSE.txt','WICK-FONT-LICENSE.txt']:
        p=Path(item)
        if p.is_dir(): shutil.copytree(p,root/p)
        else: shutil.copy(p,root/p)
    def package():
        subprocess.run(['make','-s','package'],cwd=root,check=True)
        for name in ['wick','wick.gpe']:
            assert (root/'build'/name).read_bytes()==(studio/'build/players'/name.replace('wick','studio')).read_bytes()
        with ZipFile(root/'dist/wick-tide.zip') as z:
            return {k:z.read(k) for k in z.namelist()}
    before=package()
    p=root/'scripts/boss.dum'
    p.write_text(p.read_text().replace('fire(x,z,aimDir+j);','fire(x,z,aimDir+j+1);',1))
    after=package()
    assert before.keys()==after.keys() and [k for k in before if before[k]!=after[k]]==['GAME/wick/game.vm']
    print('Changed fan angle by 22.5 degrees. Only game.vm changed. Both players identical.')
