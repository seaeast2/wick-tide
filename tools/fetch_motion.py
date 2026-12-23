"""Stage only the pinned motion inputs. Use GASSET_VAULT_DATA_DIR for a separate cache."""
import asyncio
import hashlib
import json
import os
from pathlib import Path

from vault_mcp import ClientSession, StdioServerParameters, call, stdio_client


async def main():
    root = Path(__file__).resolve().parents[1]
    dest = root / 'build/motion/source'
    dest.mkdir(parents=True, exist_ok=True)
    server = StdioServerParameters(command='gasset-vault', args=['mcp'], env=dict(os.environ))
    async with stdio_client(server) as (rd, wr), ClientSession(rd, wr) as session:
        await session.initialize()
        for asset in json.loads((root / 'rigs/motion.json').read_text()):
            path = dest / (asset['name'] + '.glb')
            if not path.exists():
                product = await call(session, 'import_asset', asset_id=asset['id'],
                                     target_dir=str(dest), engine_profile='generic',
                                     filename=path.name, project_id='wick-tide',
                                     include_dependencies=False)
                if Path(product['exported_file']).resolve() != path:
                    raise RuntimeError(product['exported_file'])
            if hashlib.sha256(path.read_bytes()).hexdigest() != asset['sha256']:
                raise ValueError(f'Unexpected motion data in {path}')
            print(path.name)


if __name__ == '__main__':
    asyncio.run(main())
