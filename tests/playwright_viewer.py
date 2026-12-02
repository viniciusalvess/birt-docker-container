"""Browser-level BIRT viewer smoke and context URL checks.

Run with BIRT_TEST_TARGETS as JSON, e.g.
[{"name":"root","base":"http://127.0.0.1:18085","context":"ROOT"},...]
"""
import json, os, pathlib
import re
from playwright.sync_api import sync_playwright

targets=json.loads(os.environ.get('BIRT_TEST_TARGETS','[{"name":"root","base":"http://127.0.0.1:18085","context":"ROOT"}]'))
out=pathlib.Path(os.environ.get('BIRT_TEST_ARTIFACTS','testdata/browser'))
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for target in targets:
        context=target['context'].strip('/')
        prefix='' if context in ('','ROOT') else '/'+context
        page=browser.new_page(ignore_https_errors=True)
        errors=[]; failed=[]; urls=[]
        page.on('console',lambda msg: errors.append(msg.text) if msg.type=='error' else None)
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.on('requestfailed',lambda req: failed.append(req.url))
        page.on('request',lambda req: urls.append(req.url))
        report=f'{target["base"].rstrip("/")}{prefix}/frameset?__report=example_simple.rptdesign&paramString=browser+test&paramInteger=2&paramList=2'
        response=page.goto(report,wait_until='networkidle',timeout=90000)
        assert response and response.status==200,(target['name'],'frameset response')
        page.get_by_text('Congratulations!',exact=False).wait_for(timeout=60000)
        body=page.locator('body').inner_text()
        assert 'browser test' in body and 'List entry 02' in body,(target['name'],'report parameters/content missing')
        static=[u for u in urls if '/webcontent/' in u]
        assert static, (target['name'],'no BIRT assets requested')
        assert all(f'{prefix}/webcontent/' in u for u in static),(target['name'],'asset escaped context',static)
        assert not failed,(target['name'],'failed requests',failed)
        assert not errors,(target['name'],'browser errors',errors)
        page.screenshot(path=str(out/f'{target["name"]}.png'),full_page=True)
        # Chart sample exercises generated images, pagination, parameter UI, and print UI.
        chart_url=f'{target["base"].rstrip("/")}{prefix}/frameset?__report=example_chart.rptdesign&paramCust=130'
        chart=page.goto(chart_url,wait_until='networkidle',timeout=90000)
        assert chart and chart.status==200
        page.get_by_text('Customer no.:',exact=False).wait_for(timeout=60000)
        assert re.search(r'Showing page\s*1\s*of\s*14',page.locator('body').inner_text()),(target['name'],'chart page count')
        assert page.locator('#Document img, #Document svg').count()>0,(target['name'],'chart image missing')
        page.get_by_title('Next page').click()
        page.wait_for_function("/Showing page\\s*2\\s*of\\s*14/.test(document.body.innerText)",timeout=30000)
        page.get_by_title('Run report').click()
        page.locator('#parameterDialog').wait_for(state='visible',timeout=10000)
        assert page.locator('#paramCust').count()==1,(target['name'],'parameter dialog missing chart parameter')
        page.locator('#parameterDialog').get_by_title('Cancel').click()
        page.locator('input[title="Print report"]').click()
        page.locator('#printReportDialog').wait_for(state='visible',timeout=10000)
        page.locator('#printReportDialog').get_by_title('Cancel').click()
        assert not failed,(target['name'],'failed requests',failed)
        assert not errors,(target['name'],'browser errors',errors)
        page.screenshot(path=str(out/f'{target["name"]}-chart.png'),full_page=True)
        print(f'PASS browser viewer {target["name"]}: simple report, chart image, 14-page navigation, parameter and print dialogs, {len(static)} context-prefixed assets; no console/network errors')
        page.close()
    browser.close()
