#!/usr/bin/env python3
"""Verify every manifest dependency JAR before custom preparation or image build."""
import hashlib, json, pathlib, sys, urllib.parse

if len(sys.argv)!=3:
    raise SystemExit('usage: verify-custom-dependencies.py JDBC_DIRECTORY dependencies.json')
directory=pathlib.Path(sys.argv[1]);manifest=pathlib.Path(sys.argv[2])
try:data=json.loads(manifest.read_text(encoding='utf-8'))
except Exception as e:raise SystemExit(f'Cannot read dependency manifest: {e}')
dependencies=data.get('dependencies')
if not isinstance(dependencies,list) or not dependencies:
    raise SystemExit('Dependency manifest must contain a nonempty dependencies list')
expected=set()
for entry in dependencies:
    source=entry.get('source','');filename=pathlib.PurePosixPath(urllib.parse.urlparse(source).path).name
    digest=entry.get('sha256','').lower()
    if not filename or len(digest)!=64:
        raise SystemExit(f"Dependency metadata lacks a URL filename or SHA-256: {entry.get('name','unknown')}")
    if filename in expected:raise SystemExit(f'Duplicate dependency filename: {filename}')
    expected.add(filename);path=directory/filename
    if not path.is_file():raise SystemExit(f'Required dependency is missing: {path}')
    actual=hashlib.sha256(path.read_bytes()).hexdigest()
    if actual!=digest:raise SystemExit(f'SHA-256 mismatch for {filename}: expected {digest}, got {actual}')
extra={p.name for p in directory.glob('*.jar')}-expected
if extra:raise SystemExit('Unmanifested JARs in custom JDBC directory: '+', '.join(sorted(extra)))
print(f'Verified {len(expected)} custom dependency JAR(s)')
