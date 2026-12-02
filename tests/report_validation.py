"""Content-level BIRT export validation against a running isolated container."""
import io, os, ssl, urllib.parse, urllib.request, zipfile
from openpyxl import load_workbook
from pypdf import PdfReader

base=os.environ.get('BIRT_TEST_URL','http://127.0.0.1:18085').rstrip('/')
context=os.environ.get('BIRT_CONTEXT_PATH','ROOT').strip('/')
prefix='' if context in ('','ROOT') else '/'+context
reports=[('example_simple.rptdesign',{'paramString':'my parameter','paramInteger':'2','paramList':'2'}),('example_chart.rptdesign',{'paramCust':'130'})]
def fetch(name,params,fmt):
    q={'__report':name,**params,'__format':fmt}
    req=urllib.request.Request(base+prefix+'/run?'+urllib.parse.urlencode(q))
    context=ssl._create_unverified_context() if base.startswith('https://') else None
    with urllib.request.urlopen(req,timeout=90,context=context) as r: return r.headers, r.read()
for name,params in reports:
    h,b=fetch(name,params,'html'); text=b.decode('utf-8','replace')
    assert 'Birt&#32;Engine' in text or 'BIRT Sample Report' in text, (name,'missing BIRT report title')
    assert 'HTTP Status' not in text and 'Type</b> Status Report' not in text, (name,'viewer error page')
    print('PASS HTML',name,len(b))
    h,b=fetch(name,params,'pdf'); assert h.get_content_type()=='application/pdf' and b.startswith(b'%PDF-'),(name,h.get_content_type(),b[:20])
    pdf=PdfReader(io.BytesIO(b)); assert len(pdf.pages)>0
    ptext=' '.join((p.extract_text() or '') for p in pdf.pages)
    if name.startswith('example_simple'): assert 'Congratulations!' in ptext
    else: assert 'Atelier graphique' in ptext and 'Customer no. Parameter "Integer": 130' in ptext
    print('PASS PDF',name,'pages',len(pdf.pages))
    h,b=fetch(name,params,'xlsx'); assert h.get_content_type()=='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    with zipfile.ZipFile(io.BytesIO(b)) as z: assert z.testzip() is None and 'xl/workbook.xml' in z.namelist()
    wb=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    vals=[str(c.value) for row in wb.active.iter_rows() for c in row if c.value is not None]
    assert vals
    if name.startswith('example_simple'): assert any('Congratulations!' in v for v in vals)
    else: assert any('Atelier graphique' in v for v in vals) and any('Customer no. Parameter "Integer"' in v for v in vals)
    print('PASS XLSX',name,'cells',len(vals))
    h,b=fetch(name,params,'xls'); assert h.get_content_type()=='application/vnd.ms-excel'
    if b.lstrip().startswith(b'<?xml'):
        import xml.etree.ElementTree as ET
        root=ET.fromstring(b); assert root.tag.endswith('Workbook')
        xtext=' '.join(root.itertext())
        if name.startswith('example_simple'): assert 'Congratulations!' in xtext
        print('PASS XLS SpreadsheetML',name)
    else:
        import xlrd
        book=xlrd.open_workbook(file_contents=b); assert book.nsheets>0
        print('PASS XLS BIFF',name,'sheets',book.nsheets)
