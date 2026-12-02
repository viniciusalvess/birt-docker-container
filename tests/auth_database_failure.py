"""Prove enabled session auth rejects valid-looking claims when its DB is unavailable."""
import os, pathlib, subprocess, time, urllib.error, urllib.parse, urllib.request

version=os.environ.get('BIRT_VERSION','4.25.0')
image=f'viniciusalvess/birt-docker:{version}-dev'
network=os.environ.get('BIRT_TEST_DOCKER_NETWORK')
if not network: raise SystemExit('Set BIRT_TEST_DOCKER_NETWORK to the isolated release-test network.')
name=f'birt-auth-db-unavailable-{os.getpid()}'
reports=pathlib.Path('testdata/reports').resolve().as_posix()
cmd=['docker','run','-d','--name',name,'--network',network,'-p','127.0.0.1::8080',
     '-e','BIRT_CONTEXT_PATH=ROOT','-e','BIRT_USE_SESSION_ID=true',
     '-e','DB_SERVER=127.0.0.1','-e','DB_PORT=3306','-e','DB_USERNAME=synthetic',
     '-e','DB_PASSWORD=synthetic-only','-e','DB_DATABASE=unavailable','-e','DB_DRIVERCLASS=com.mysql.cj.jdbc.Driver','-e','DB_TYPE=mysql',
     '-v',f'{reports}:/opt/birt/reports:ro',image]
subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
try:
    port=None
    for _ in range(90):
        out=subprocess.check_output(['docker','port',name,'8080/tcp'],text=True).strip()
        if out:
            port=int(out.rsplit(':',1)[1]);break
        time.sleep(1)
    if port is None: raise AssertionError('Docker did not assign a test port')
    base=f'http://127.0.0.1:{port}'
    deadline=time.time()+90
    while time.time()<deadline:
        try:
            with urllib.request.urlopen(base+'/healthz.jsp',timeout=3) as response:
                if response.status==200: break
        except Exception: time.sleep(2)
    else: raise AssertionError('Auth test container did not become healthy')
    claims={'__sid':'synthetic-valid-looking-session','__userid':'20','__tenantid':'10','__user_uuid':'user-hash-synthetic','__tenant_uuid':'tenant-hash-synthetic','__report':'example_simple.rptdesign'}
    url=base+'/frameset?'+urllib.parse.urlencode(claims)
    try:
        with urllib.request.urlopen(url,timeout=20) as response: status=response.status
    except urllib.error.HTTPError as error: status=error.code
    assert status==401,('authentication DB unavailable must fail closed',status)
    print('PASS enabled authentication returns 401 with unreachable JNDI database; health stays available')
finally:
    subprocess.run(['docker','rm','-f',name],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
