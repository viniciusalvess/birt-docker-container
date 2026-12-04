"""Check pt_BR toolbar strings and the viewer dialogs opened by those actions."""
import os
import urllib.parse
from playwright.sync_api import sync_playwright

base=os.environ.get('BIRT_TEST_URL','http://127.0.0.1:18081').rstrip('/')
context=os.environ.get('BIRT_CONTEXT_PATH','birt-reports').strip('/')
prefix='' if context in ('','ROOT') else '/'+context
query=urllib.parse.urlencode({
    '__report':'example_simple.rptdesign',
    'paramString':'Portuguese UI test',
    'paramInteger':'2',
    'paramList':'2',
    '__locale':'pt_BR',
})

dialogs=(
    ('Executar relatório','parameterDialog','Parâmetros'),
    ('Exportar dados','simpleExportDataDialog','Formato de exportação'),
    ('Exportar relatório','exportReportDialog','Formato de exportação'),
    ('Imprimir relatório','printReportDialog','Formato de impressão'),
)
toolbar=('Executar relatório','Alternar sumário','Exportar dados','Exportar relatório','Imprimir relatório')

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page()
    response=page.goto(f'{base}{prefix}/frameset?{query}',wait_until='networkidle',timeout=90000)
    assert response and response.status==200, 'viewer did not load'
    text=' '.join(page.locator('body').inner_text().split())
    assert 'Congratulations!' in text, 'synthetic report content did not render'
    assert 'Exibindo página' in text and 'Ir para a página:' in text, 'pt_BR page navigation labels missing'
    for label in toolbar:
        assert page.get_by_title(label).count()>0, f'pt_BR toolbar label missing: {label}'
    for button,dialog_id,expected in dialogs:
        page.get_by_title(button).first.click()
        dialog=page.locator('#'+dialog_id)
        dialog.wait_for(state='visible',timeout=10000)
        assert expected in dialog.inner_text(), f'pt_BR dialog label missing: {expected}'
        dialog.get_by_title('Cancelar').click()
    browser.close()

print('PASS pt_BR viewer toolbar and parameter, data export, report export, and print dialogs')
