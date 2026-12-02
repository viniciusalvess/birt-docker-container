"""Stable BuildKit cache key for every version-specific customization input."""
import hashlib, pathlib, sys

root=pathlib.Path(__file__).resolve().parents[1]
version=sys.argv[1] if len(sys.argv)>1 else None
if not version or not version.replace('.','').isdigit():
    raise SystemExit('Usage: python scripts/hash-custom-inputs.py VERSION')
base=root/'custom'/version
required=[base/'customization.json',base/'dependencies.json',base/'jdbc',base/'webapp',base/'src']
for path in required:
    if not path.exists(): raise SystemExit(f'Required customization input missing: {path.relative_to(root)}')
files=[p for p in required if p.is_file()]
for path in required:
    if path.is_dir(): files.extend(p for p in path.rglob('*') if p.is_file())
if not any((base/'src').rglob('*.java')): raise SystemExit(f'No customization Java sources in {base.relative_to(root)}/src')
digest=hashlib.sha256()
for path in sorted(files,key=lambda p:p.relative_to(base).as_posix()):
    digest.update(path.relative_to(base).as_posix().encode('utf-8')+b'\0')
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
    digest.update(b'\0')
print(digest.hexdigest())
