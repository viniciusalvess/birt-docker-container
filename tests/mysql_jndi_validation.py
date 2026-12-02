"""Validate a synthetic MySQL JNDI lookup and content-bearing BIRT report."""
import io, os, subprocess, urllib.parse, urllib.request
from pypdf import PdfReader

container=os.environ['BIRT_TEST_CONTAINER']
base=os.environ.get('BIRT_TEST_URL','http://127.0.0.1:18094').rstrip('/')
ctx=os.environ.get('BIRT_CONTEXT_PATH','birt-reports').strip('/')
prefix='' if ctx in ('','ROOT') else '/'+ctx
target='/opt/birt/deploy/current/__mysql_jndi_check.jsp'
subprocess.run(['docker','cp','tests/jndi-mysql-check.jsp',f'{container}:{target}'],check=True,stdout=subprocess.DEVNULL)
try:
    with urllib.request.urlopen(base+prefix+'/__mysql_jndi_check.jsp',timeout=30) as response:
        direct=response.read().decode('utf-8','replace').strip()
    assert direct=='OK:SYNTHETIC JNDI REPORT:1000.0',repr(direct)
    print('PASS Connector/J, Tomcat JNDI lookup, synthetic MySQL SQL query')
    q={'__report':'jndi_mysql_chart.rptdesign','paramCust':'131','__format':'pdf'}
    with urllib.request.urlopen(base+prefix+'/run?'+urllib.parse.urlencode(q),timeout=90) as response:
        body=response.read()
        assert response.headers.get_content_type()=='application/pdf' and body.startswith(b'%PDF-')
    pages=PdfReader(io.BytesIO(body)).pages
    text=' '.join(page.extract_text() or '' for page in pages)
    assert pages and 'SYNTHETIC JNDI REPORT' in text and '1,000.00' in text,text
    print('PASS MySQL-backed BIRT report and synthetic row')
finally:
    subprocess.run(['docker','exec',container,'rm','-f',target],check=False,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
