"""Run against an isolated custom BIRT container connected to Firebird test data."""
import io, os, subprocess, urllib.error, urllib.parse, urllib.request
from pypdf import PdfReader

container=os.environ['BIRT_TEST_CONTAINER']
db_container=os.environ.get('BIRT_FIREBIRD_DB_CONTAINER')
if not db_container:
    raise SystemExit('Set BIRT_FIREBIRD_DB_CONTAINER to the isolated synthetic Firebird container.')
db_password=os.environ.get('BIRT_FIREBIRD_SYSDBA_PASSWORD')
if not db_password:
    raise SystemExit('Set BIRT_FIREBIRD_SYSDBA_PASSWORD for the isolated test database.')
db_path=os.environ.get('BIRT_FIREBIRD_DATABASE','/var/lib/firebird/data/birt_test.fdb')
sql_target='/tmp/birt-firebird-fixture.sql'
subprocess.run(['docker','cp','tests/firebird-fixture.sql',f'{db_container}:{sql_target}'],check=True,stdout=subprocess.DEVNULL)
try:
    subprocess.run(['docker','exec',db_container,'/opt/firebird/bin/isql','-user','SYSDBA','-password',db_password,
                    '-input',sql_target,db_path],check=True,
                   stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
finally:
    subprocess.run(['docker','exec',db_container,'rm','-f',sql_target],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
base=os.environ.get('BIRT_TEST_URL','http://127.0.0.1:18090').rstrip('/')
context=os.environ.get('BIRT_CONTEXT_PATH','ROOT').strip('/')
prefix='' if context in ('','ROOT') else '/'+context
target='/opt/birt/deploy/current/__firebird_jndi_check.jsp'
subprocess.run(['docker','cp','tests/jndi-firebird-check.jsp',f'{container}:{target}'],check=True,stdout=subprocess.DEVNULL)
try:
    with urllib.request.urlopen(base+prefix+'/__firebird_jndi_check.jsp',timeout=30) as r:
        check=r.read().decode('utf-8','replace')
    check=check.strip()
    assert check=='OK:SYNTHETIC FIREBIRD REPORT:1000.0',repr(check)
    print('PASS Jaybird driver, Tomcat JNDI DataSource, Firebird SQL query')
    # The inherited sample applies a strict CUSTOMERNUMBER < paramCust
    # list filter. The synthetic row is 130, so use 131 to include it.
    q={'__report':'jndi_firebird_chart.rptdesign','paramCust':'131','__format':'pdf'}
    with urllib.request.urlopen(base+prefix+'/run?'+urllib.parse.urlencode(q),timeout=90) as r:
        body=r.read();assert r.headers.get_content_type()=='application/pdf' and body.startswith(b'%PDF-')
    text=' '.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(body)).pages)
    assert 'SYNTHETIC FIREBIRD REPORT' in text and '1,000.00' in text, 'BIRT report did not render expected Firebird row'
    print('PASS Firebird BIRT report and synthetic record')
finally:
    subprocess.run(['docker','exec',container,'rm','-f',target],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
