"""Test the ES combat path after warmup without assuming a host frame rate."""
import re
from pathlib import Path

base=Path('build')
log=(base/'layers.log').read_text()
for name in ('RESIDENT ES','RESIDENT LOW','RESIDENT STILL'):
    result=re.search(rf'^{name} ms=\d+ B=(\d+) batches=(\d+) mesh_calls=(\d+) vertices=(\d+)$',log,re.MULTILINE)
    assert result and int(result[1])<320*240*2 and int(result[2])>0, name

def frame(index):
    prefix=b'P6\n320 240\n255\n'
    data=(base/f'compare-{index}.ppm').read_bytes()
    assert data.startswith(prefix) and len(data)==len(prefix)+320*240*3
    return data[len(prefix):]

before,after=frame(0),frame(1)
# Converting RGB565 directly to the target avoids the old green-channel loss.
# Compare both HUD bands and the playfield independently.
for y0,y1 in ((0,20),(20,219),(219,240)):
    area=slice(y0*960,y1*960)
    delta=[abs(a-b) for a,b in zip(before[area],after[area])]
    error=sum(delta)/len(delta)
    print(f'rows {y0}..{y1-1} mean channel error {error:.2f}')
    assert error<(12 if y0==20 else 5)
assert after!=frame(4)

def workload(name):
    result=re.search(rf'^{name} .* mesh_calls=(\d+) vertices=(\d+)$',log,re.MULTILINE)
    return tuple(map(int,result.groups()))

reference=workload("RESIDENT ES")
indexed=workload("INDEXED FLAT")
merged=workload("MERGED FLAT")
assert frame(5)==after, 'Indexed shading changed pixels'
assert indexed[1]<reference[1] and merged[0]<reference[0]
other=frame(6)
changed=sum(after[i:i+3]!=other[i:i+3] for i in range(0,len(after),3))
print('indexed pixels changed 0, merged pixels changed',changed)
assert changed<320*240//1000
