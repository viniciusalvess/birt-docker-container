"""Run the full content/browser/locale/auth/database/image/restart suite against isolated services.

Configure disposable test services on the default ports documented in docs/testing.md,
or override the BIRT_TEST_* environment variables. Continues after failures and writes
testdata/release-validation-latest.json; exits nonzero if any required category fails.
"""
import datetime, json, os, pathlib, subprocess, sys

root=pathlib.Path(__file__).resolve().parents[1]
results=[]
def run(category,script,env=None):
    merged=os.environ.copy();merged['PYTHONIOENCODING']='utf-8'
    if env:merged.update(env)
    proc=subprocess.run([sys.executable,str(root/script)],cwd=root,env=merged)
    result={'category':category,'status':'PASS' if proc.returncode==0 else 'FAIL','exit_code':proc.returncode}
    results.append(result);print(f"{result['status']} {category}",flush=True)

run('mysql_synthetic_fixture','tests/initialize_mysql_fixture.py')

report_targets=[
    ('standard_root','BIRT_STANDARD_URL','http://127.0.0.1:18085','ROOT'),
    ('custom_development_named','BIRT_NAMED_DEV_URL','http://127.0.0.1:18091','birt-reports'),
    ('custom_production_https_proxy','BIRT_PRODUCTION_URL','https://localhost','birt-reports'),
]
for category,var,default,context in report_targets:
    run(f'report_exports_{category}','tests/report_validation.py',{'BIRT_TEST_URL':os.environ.get(var,default),'BIRT_CONTEXT_PATH':context})

browser=[{'name':'standard-root-http','base':os.environ.get('BIRT_STANDARD_URL','http://127.0.0.1:18085'),'context':'ROOT'},
         {'name':'custom-named-http','base':os.environ.get('BIRT_NAMED_DEV_URL','http://127.0.0.1:18091'),'context':'birt-reports'},
         {'name':'custom-named-https-proxy','base':os.environ.get('BIRT_PRODUCTION_URL','https://localhost'),'context':'birt-reports'}]
run('playwright_browsers','tests/playwright_viewer.py',{'BIRT_TEST_TARGETS':json.dumps(browser)})
run('portuguese_locale','tests/locale_validation.py',{'BIRT_TEST_URL':os.environ.get('BIRT_LOCALE_URL','http://127.0.0.1:18093'),'BIRT_CONTEXT_PATH':os.environ.get('BIRT_LOCALE_CONTEXT','reports')})
run('mysql_jndi_report','tests/mysql_jndi_validation.py',{'BIRT_TEST_CONTAINER':os.environ.get('BIRT_MYSQL_CONTAINER',''),'BIRT_TEST_URL':os.environ.get('BIRT_MYSQL_URL','http://127.0.0.1:18094'),'BIRT_CONTEXT_PATH':os.environ.get('BIRT_MYSQL_CONTEXT','reports')})
run('session_authentication_root','tests/auth_integration.py',{'BIRT_TEST_URL':os.environ.get('BIRT_AUTH_ROOT_URL','http://127.0.0.1:18087'),'BIRT_CONTEXT_PATH':'ROOT'})
run('session_authentication_named','tests/auth_integration.py',{'BIRT_TEST_URL':os.environ.get('BIRT_AUTH_URL','http://127.0.0.1:18088'),'BIRT_CONTEXT_PATH':'birt-reports'})
run('auth_database_unavailable_fail_closed','tests/auth_database_failure.py')
for category,container_var,url_var,context,default_url in [
    ('firebird_jndi_report_root','BIRT_FIREBIRD_ROOT_CONTAINER','BIRT_FIREBIRD_ROOT_URL','ROOT','http://127.0.0.1:18090'),
    ('firebird_jndi_report_named','BIRT_FIREBIRD_NAMED_CONTAINER','BIRT_FIREBIRD_NAMED_URL','birt-reports','http://127.0.0.1:18092')]:
    container=os.environ.get(container_var,'')
    if not container or not os.environ.get('BIRT_FIREBIRD_DB_CONTAINER') or not os.environ.get('BIRT_FIREBIRD_SYSDBA_PASSWORD'):
        results.append({'category':category,'status':'FAIL','exit_code':2,'detail':f'Set {container_var}, BIRT_FIREBIRD_DB_CONTAINER, and BIRT_FIREBIRD_SYSDBA_PASSWORD for isolated Firebird services.'})
    else:
        run(category,'tests/firebird_jndi_validation.py',{'BIRT_TEST_CONTAINER':container,'BIRT_TEST_URL':os.environ.get(url_var,default_url),'BIRT_CONTEXT_PATH':context})
run('report_mount_restart','tests/mount_restart_validation.py')
run('image_metadata_and_separation','tests/image_security_validation.py')

passed=sum(x['status']=='PASS' for x in results);failed=sum(x['status']=='FAIL' for x in results)
report={'version':os.environ.get('BIRT_VERSION','4.25.0'),'validated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'PASS' if failed==0 else 'FAIL','categories_total':len(results),'categories_passed':passed,'categories_failed':failed,'categories_skipped':0,'results':results}
out=root/'testdata'/'release-validation-latest.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(f'Wrote {out.relative_to(root)}; suite {report["status"]}',flush=True)
raise SystemExit(0 if report['status']=='PASS' else 1)
