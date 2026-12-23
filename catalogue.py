"""Build the public website index without reading private sources or executing modules."""
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

REPO = 'alfie1706/dbench-releases'
BASE = f'https://github.com/{REPO}/releases/download/'
KEY = 'NkB9LADJQpXOaLxa43xqIs1u8g4FBKR-BNPPk02defg'
VERSION = r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
SYSTEMS = ['macos-aarch64','windows-x86_64','macos-x86_64']


def download(tag, name, limit):
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(['gh','release','download',tag,'--repo',REPO,'--pattern',name,
                        '--dir',temp],timeout=120,check=True)
        with (Path(temp)/name).open('rb') as stream:
            data = stream.read(limit+1)
        if not 0 < len(data) <= limit:
            raise ValueError('Unexpected release asset length')
        return data


def decode(text):
    return base64.b64decode(text+'='*(-len(text)%4),altchars=b'-_',validate=True)


def catalogue(number):
    envelope = json.loads(download(f'catalogue-{number}','catalogue.json',8*1024**2))
    if (envelope['format'],envelope['purpose'],envelope['key_id']) != ('dbench.signed.v1','catalogue','catalogue-v1'):
        raise ValueError('Unexpected catalogue type')
    raw = decode(envelope['payload'])
    Ed25519PublicKey.from_public_bytes(decode(KEY)).verify(decode(envelope['signature']),
        b'dbench.signed.v1\0catalogue\0catalogue-v1\0'+raw)
    doc = json.loads(raw)
    if doc['sequence'] != number or doc['product'] != 'dbench' or doc['schema_version'] != 1:
        raise ValueError('Unexpected catalogue')
    return doc['entries']


def metadata(item):
    ident, version, target = (item[k] for k in ('module_id','version','target'))
    if not re.fullmatch('[a-z][a-z0-9-]{0,63}',ident) or not re.fullmatch(VERSION,version) or target not in SYSTEMS:
        raise ValueError('Invalid module entry')
    tag = f'{ident}-v{version}-{target}'
    name = tag+'.dbench-module'
    ref = item['archive']
    if ref['url'] != BASE+tag+'/'+name:
        raise ValueError('Unexpected download destination')
    data = download(tag,name,64*1024**2)
    if hashlib.sha256(data).hexdigest() != ref['sha256'] or len(data) != ref['size_bytes']:
        raise ValueError('Module checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.namelist().count('module.json') != 1 or archive.getinfo('module.json').file_size > 1024**2:
            raise ValueError('Invalid manifest')
        doc = json.loads(archive.read('module.json'))
    if doc['id'] != ident or doc['version'] != version:
        raise ValueError('Incorrect module')
    return {k:doc[k] for k in ('name','description','icon')}


def build(releases):
    modules = json.loads(Path('preview.json').read_text())
    catalogues, desktops = [], []
    for r in releases:
        if r['draft'] or r['prerelease']:
            continue
        tag = r['tag_name']
        if re.fullmatch('catalogue-[1-9][0-9]*',tag):
            catalogues.append(int(tag[10:]))
        if re.fullmatch('core-v'+VERSION,tag):
            desktops.append((tuple(map(int,tag[6:].split('.'))),r))
    if catalogues:
        entries = sorted(catalogue(max(catalogues)),key=lambda i:tuple(map(int,i['version'].split('.'))),reverse=True)
        for item in entries:
            ident = item['module_id']
            if ident not in modules or 'targets' not in modules[ident]:
                modules[ident] = dict(metadata(item),targets={})
            modules[ident]['targets'][item['target']] = item['version']
    desktop = {}
    if desktops:
        _,r = max(desktops,key=lambda entry:entry[0])
        for asset in r['assets']:
            for system in SYSTEMS:
                if asset['name'] == 'dbench-'+system+'.zip':
                    desktop[system] = BASE+r['tag_name']+'/'+asset['name']
        if desktop:
            desktop['version'] = r['tag_name'][6:]
    return dict(desktop=desktop,modules=modules)


if __name__ == '__main__':
    pages = json.loads(subprocess.check_output(['gh','api','--paginate','--slurp',
                        f'repos/{REPO}/releases?per_page=100'],timeout=90))
    result = build([r for page in pages for r in page])
    Path('web/index.json').write_text(json.dumps(result,ensure_ascii=False))
