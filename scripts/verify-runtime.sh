#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: verify-runtime.sh VERSION}
root=$(cd "$(dirname "$0")/.." && pwd)
source "$root/scripts/lib/python.sh"
"$PYTHON_BIN" - "$root" "$version" <<'PY'
import hashlib,json,pathlib,sys,zipfile
root=pathlib.Path(sys.argv[1]); v=sys.argv[2]; meta=json.loads((root/v/'release.json').read_text(encoding='utf-8-sig'))
archive=root/v/meta['runtime_filename']
if not archive.is_file(): raise SystemExit(f'Runtime archive missing: {archive}; run download-runtime.sh {v}')
h=hashlib.sha512()
with archive.open('rb') as f:
    for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
if h.hexdigest()!=meta['sha512']: raise SystemExit('Runtime SHA-512 mismatch')
with zipfile.ZipFile(archive) as z:
    for item in z.infolist():
        p=pathlib.PurePosixPath(item.filename)
        if p.is_absolute() or '..' in p.parts: raise SystemExit(f'Unsafe ZIP member: {item.filename}')
    if 'WebViewerExample/WEB-INF/web.xml' not in z.namelist(): raise SystemExit('WebViewerExample/WEB-INF/web.xml missing')
dest=root/v/'build'/'extracted'; marker=dest/'WebViewerExample'/'WEB-INF'/'web.xml'
if not marker.exists():
    dest.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z: z.extractall(dest)
print(f'Verified {archive.name}; SHA-512 {h.hexdigest()}; extraction {dest}')
PY
