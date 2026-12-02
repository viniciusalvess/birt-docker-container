"""Initialize only the explicitly named isolated MySQL test container."""
import os, pathlib, subprocess, time

container=os.environ.get('BIRT_MYSQL_DB_CONTAINER')
password=os.environ.get('BIRT_MYSQL_ROOT_PASSWORD')
if not container or not password:
    raise SystemExit('Set BIRT_MYSQL_DB_CONTAINER and BIRT_MYSQL_ROOT_PASSWORD for the isolated MySQL test service.')
sql=(pathlib.Path(__file__).resolve().parent/'mysql-auth-fixture.sql').read_bytes()
last=None
for _ in range(45):
    proc=subprocess.run(['docker','exec','-i','-e',f'MYSQL_PWD={password}',container,'mysql','-uroot'],input=sql,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if proc.returncode==0:
        print('PASS initialized synthetic Laravel session and BIRT_CUSTOMERS schemas in isolated MySQL')
        break
    last=proc.stderr.decode('utf-8','replace')
    time.sleep(2)
else:
    raise SystemExit(f'Could not initialize isolated MySQL fixture: {last}')
