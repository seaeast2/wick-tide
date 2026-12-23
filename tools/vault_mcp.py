"""Resolve and stage GLBs from GAssetVault's stdio MCP server. No HTTP service."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from palette import models, district_models

async def call(session,name,**args):
    r=await session.call_tool(name,args)
    if r.is_error:
        raise RuntimeError(f'{name}: {r.content[0].text}')
    v=r.structured_content
    if isinstance(v,dict) and set(v)=={'result'}:v=v['result']
    if v is None:
        data=[json.loads(t.text) for t in r.content]
        return data if name.startswith(('list','search')) else data[0]
    return v

async def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--vault',type=Path,help='Optional working copy of the vault index')
    p.add_argument('--out',type=Path,default=Path('build/vault'))
    p.add_argument('--search')
    args=p.parse_args()
    env=dict(os.environ)
    if args.vault:env['GASSET_VAULT_DATA_DIR']=str(args.vault.resolve())
    params=StdioServerParameters(command='gasset-vault',args=['mcp'],env=env)
    async with stdio_client(params) as (rd,wr), ClientSession(rd,wr) as session:
        info=await session.initialize()
        print(info.server_info.name,info.protocol_version,flush=True)
        if args.search:
            rows=await call(session,'search_assets',query=args.search,limit=20)
            for row in rows:print(row['pack_name'],row['name'],row['id'])
            return
        out=args.out.resolve()
        out.mkdir(parents=True,exist_ok=True)
        packs={x['id']:x['name'] for x in await call(session,'list_packs')}
        manifest={}
        for pack,name in dict.fromkeys([(33,'Characters')]+[(pk,n) for pk,n,_ in models+district_models]):
            rows=await call(session,'search_assets',query=name,asset_type='3d',pack_name=packs[pack],limit=100)
            hits=[a for a in rows if a['name']==name and a['pack_id']==pack]
            if len(hits)!=1:raise ValueError((pack,name,len(hits)))
            hit=hits[0]
            product=await call(session,'import_asset',asset_id=hit['id'],target_dir=str(out),
                               engine_profile='generic',filename=name+'.glb',project_id='wick-tide',
                               include_dependencies=False)
            file=Path(product['exported_file'])
            data=file.read_bytes()
            if data[:4]!=b'glTF':raise ValueError(file)
            manifest[name]=dict(id=hit['id'],pack=packs[pack],sha256=hashlib.sha256(data).hexdigest())
            print(name,len(data),'bytes',flush=True)
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__':asyncio.run(main())
