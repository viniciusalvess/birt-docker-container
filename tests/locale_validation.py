"""Validate UTF-8/pt_BR report display and PDF/XLSX output in a custom image."""
import io, os, pathlib, urllib.parse, urllib.request, zipfile
import fitz
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

heading = "Rel" + chr(0xF3) + "rio sint" + chr(0xE9) + "tico: a" + chr(0xE7) + chr(0xE3) + "o"
base=os.environ.get('BIRT_TEST_URL','http://127.0.0.1:18093').rstrip('/')
ctx=os.environ.get('BIRT_CONTEXT_PATH','reports').strip('/')
prefix='' if ctx in ('','ROOT') else '/'+ctx
report='portuguese.rptdesign'
params={'paramString':'teste','paramInteger':'2','paramList':'2'}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True);page=browser.new_page()
    errors=[];page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    page.goto(base+prefix+'/frameset?'+urllib.parse.urlencode({'__report':report,**params}),wait_until='networkidle',timeout=90000)
    body=page.locator('body').inner_text()
    assert heading in body and '2 de dez.' in body, 'HTML Portuguese content/date formatting missing'
    normalized=' '.join(body.split())
    assert '12.345,67' in normalized and 'R$' in normalized and '1.234,56' in normalized, 'pt_BR number/currency formatting missing: '+normalized
    assert not errors,errors
    pathlib.Path(os.environ.get('BIRT_TEST_ARTIFACTS','testdata/browser')).mkdir(parents=True,exist_ok=True)
    page.screenshot(path=os.path.join(os.environ.get('BIRT_TEST_ARTIFACTS','testdata/browser'),'portuguese.png'),full_page=True)
    browser.close()
print('PASS Portuguese browser text and localized date')

def fetch(fmt):
    q={'__report':report,**params,'__format':fmt}
    with urllib.request.urlopen(base+prefix+'/run?'+urllib.parse.urlencode(q),timeout=90) as r:return r.headers,r.read()
h,b=fetch('pdf');assert h.get_content_type()=='application/pdf' and b.startswith(b'%PDF-')
pdf=fitz.open(stream=b,filetype='pdf');text=' '.join(p.get_text() for p in pdf)
assert pdf.page_count>0 and heading in text,text
normalized=' '.join(text.split())
assert '12.345,67' in normalized and 'R$' in normalized and '1.234,56' in normalized, 'pt_BR PDF number/currency formatting missing: '+normalized
pdf[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(os.path.join(os.environ.get('BIRT_TEST_ARTIFACTS','testdata/browser'),'portuguese-pdf.png'))
print('PASS Portuguese PDF glyph rendering and visual artifact')
h,b=fetch('xlsx');assert h.get_content_type()=='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
wb=load_workbook(io.BytesIO(b),read_only=True,data_only=True);values=' '.join(str(c.value) for row in wb.active.iter_rows() for c in row if c.value is not None)
assert heading in values,values
print('PASS Portuguese XLSX text')
