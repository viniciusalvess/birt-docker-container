#!/usr/bin/env python3
"""Discover, download, and verify an official Eclipse BIRT runtime."""
import hashlib, json, os, pathlib, re, sys, tempfile, urllib.request, zipfile

version=sys.argv[1] if len(sys.argv)>1 else None
if not version or not re.fullmatch(r'\d+\.\d+\.\d+',version): raise SystemExit('usage: download-runtime.py VERSION')
root=pathlib.Path(__file__).resolve().parents[1]; out=root/version; out.mkdir(parents=True,exist_ok=True)
release=f'https://download.eclipse.org/birt/updates/release/{version}'
with urllib.request.urlopen(release+'/index.html',timeout=40) as r: page=r.read().decode('utf-8','replace')
matches=re.findall(r'birt-runtime-'+re.escape(version)+r'-\d{12}\.zip',page)
if not matches: raise SystemExit(f'No regular runtime listed at {release}/index.html')
filename=matches[0]; url=f'{release}/downloads/{filename}'
with urllib.request.urlopen(url+'.sha512',timeout=40) as r: checksum_text=r.read().decode('ascii','replace')
m=re.search(r'\b([a-fA-F0-9]{128})\b',checksum_text)
if not m: raise SystemExit('Official .sha512 sidecar contained no SHA-512 digest')
expected=m.group(1).lower(); target=out/filename
def digest(path):
 h=hashlib.sha512()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
if not target.exists() or digest(target)!=expected:
 fd,tmp=tempfile.mkstemp(prefix=filename+'.',suffix='.part',dir=out); os.close(fd); tmp=pathlib.Path(tmp)
 try:
  with urllib.request.urlopen(url,timeout=120) as r, tmp.open('wb') as f:
   while True:
    b=r.read(1024*1024)
    if not b: break
    f.write(b)
  got=digest(tmp)
  if got!=expected: raise SystemExit(f'SHA-512 mismatch: expected {expected}, received {got}')
  os.replace(tmp,target)
 finally:
  if tmp.exists(): tmp.unlink()
if digest(target)!=expected: raise SystemExit('Archive verification failed')
with zipfile.ZipFile(target) as z:
 for i in z.infolist():
  p=pathlib.PurePosixPath(i.filename)
  if p.is_absolute() or '..' in p.parts: raise SystemExit('Unsafe ZIP path: '+i.filename)
 if 'WebViewerExample/WEB-INF/web.xml' not in z.namelist(): raise SystemExit('Expected viewer application missing')
meta={'version':version,'upstream_build':re.search(r'-(\d{12})\.zip$',filename).group(1),'release_url':release+'/index.html','runtime_url':url,'runtime_filename':filename,'sha512':expected,'checksum_source':url+'.sha512','java':'21 (runtime contains class file version 65)','servlet_api':'Jakarta Servlet 6.1; JSP 3.1','tomcat':'11.0.29','tomcat_image':'tomcat:11.0.29-jdk21-temurin-noble@sha256:06185715374f3f61789566da172a9d38a002da5a6fc946c6b05493df10dfbe13','tomcat_java':'Temurin 21.0.13.1+2','archive_layout':'WebViewerExample deployable viewer; ReportEngine engine and samples'}
(out/'release.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
print(f'Verified {target} SHA-512 {expected}')
