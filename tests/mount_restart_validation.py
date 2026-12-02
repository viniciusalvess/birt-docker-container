"""Verify ROOT legacy and named stable report mounts survive a container restart."""
import hashlib, os, pathlib, subprocess, time, urllib.error, urllib.parse, urllib.request

root=pathlib.Path(__file__).resolve().parents[1]
fixture=root/'testdata'/'reports'/'example_simple.rptdesign'
expected=hashlib.sha256(fixture.read_bytes()).hexdigest()
targets=[
    ('BIRT_REPORT_ROOT_CONTAINER','BIRT_REPORT_ROOT_URL','ROOT','/usr/local/tomcat/webapps/ROOT/report'),
    ('BIRT_REPORT_NAMED_CONTAINER','BIRT_REPORT_NAMED_URL','birt-reports','/opt/birt/reports'),
]
for name_var,url_var,context,mount in targets:
    name=os.environ.get(name_var)
    if not name: raise SystemExit(f'Set {name_var} to the isolated mounted-report container.')
    base=os.environ.get(url_var, 'http://127.0.0.1:18085' if context=='ROOT' else 'http://127.0.0.1:18091').rstrip('/')
    prefix='' if context=='ROOT' else '/'+context
    digest=subprocess.check_output(['docker','exec',name,'sha256sum',mount+'/example_simple.rptdesign'],text=True).split()[0]
    assert digest==expected,(name,'mounted report checksum mismatch before restart')
    subprocess.run(['docker','restart',name],check=True,stdout=subprocess.DEVNULL)
    deadline=time.time()+90
    while time.time()<deadline:
        try:
            with urllib.request.urlopen(base+prefix+'/healthz.jsp',timeout=3) as response:
                if response.status==200: break
        except Exception: time.sleep(2)
    else: raise AssertionError(f'{name} did not become healthy after restart')
    q=urllib.parse.urlencode({'__report':'example_simple.rptdesign','paramString':'my parameter','paramInteger':'2','paramList':'2','__format':'pdf'})
    with urllib.request.urlopen(base+prefix+'/run?'+q,timeout=90) as response:
        body=response.read();assert response.headers.get_content_type()=='application/pdf' and body.startswith(b'%PDF-')
    digest=subprocess.check_output(['docker','exec',name,'sha256sum',mount+'/example_simple.rptdesign'],text=True).split()[0]
    assert digest==expected,(name,'mounted report changed across restart')
    print(f'PASS {context} report mount survives restart and executes PDF')
