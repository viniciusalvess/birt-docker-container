"""Check image metadata, standard/custom separation, and absence of baked test secrets."""
import json, os, ssl, subprocess, urllib.error, urllib.request

version='4.25.0'
images=[(f'viniciusalvess/birt-docker:{version}','custom','production'),
        (f'viniciusalvess/birt-docker:{version}-dev','custom','development'),
        (f'viniciusalvess/birt-docker:{version}-standard','standard','production'),
        (f'viniciusalvess/birt-docker:{version}-standard-dev','standard','development')]
for image,variant,profile in images:
    metadata=json.loads(subprocess.check_output(['docker','image','inspect',image],text=True))[0]
    labels=metadata['Config'].get('Labels') or {}
    expected={'org.opencontainers.image.version':version,'io.viniciusalvess.birt.variant':variant,'io.viniciusalvess.birt.profile':profile,'io.viniciusalvess.birt.tomcat':'11.0.29'}
    for key,value in expected.items(): assert labels.get(key)==value,(image,key,labels.get(key))
    env='\n'.join(metadata['Config'].get('Env') or [])
    assert 'TOMCAT_VERSION=11.0.29' in env and 'JAVA_VERSION=jdk-21' in env,(image,'unexpected Java/Tomcat runtime',env)
    assert not any(secret in env for secret in ('IsolatedTestOnly','SYNTHETIC JNDI','valid-session-synthetic')),(image,'test secret/data in image environment')
    print('PASS image metadata and no test credentials in config',image)
    checks=(
        "test -d /opt/birt/template/WEB-INF && test -x /usr/local/bin/birt-entrypoint",
        "test ! -e /opt/birt/template/report/jndi_mysql_chart.rptdesign && test ! -e /opt/birt/template/report/jndi_firebird_chart.rptdesign",
    )
    if variant=='standard':
        checks += ("test ! -e /usr/local/tomcat/lib/mysql-connector-j-8.4.0.jar && test ! -e /usr/local/tomcat/lib/jaybird-5.0.3.java11.jar",)
        checks += ("test ! -e /opt/birt/template/WEB-INF/classes/com/viniciusalvess/birt/SessionAuthorizationFilter.class",)
    else:
        checks += ("test -e /usr/local/tomcat/lib/mysql-connector-j-8.4.0.jar && test -e /usr/local/tomcat/lib/jaybird-5.0.3.java11.jar",)
        checks += ("test -e /opt/birt/template/WEB-INF/classes/com/viniciusalvess/birt/SessionAuthorizationFilter.class",)
    for command in checks:
        subprocess.run(['docker','run','--rm','--entrypoint','/bin/sh',image,'-c',command],check=True,stdout=subprocess.DEVNULL)
    print(f'PASS {variant} dependency and authentication separation ({profile})')
for label,base,prefix in [
    ('standard-root',os.environ.get('BIRT_STANDARD_URL','http://127.0.0.1:18085'),''),
    ('custom-named-http',os.environ.get('BIRT_NAMED_DEV_URL','http://127.0.0.1:18091'),'/birt-reports'),
    ('custom-named-https',os.environ.get('BIRT_PRODUCTION_URL','https://localhost'),'/birt-reports')]:
    url=base.rstrip('/')+prefix+'/report/example_simple.rptdesign'
    context=ssl._create_unverified_context() if url.startswith('https://') else None
    try:
        with urllib.request.urlopen(url,timeout=20,context=context) as response:
            raise AssertionError(f'{label} exposed a private report through static HTTP (status {response.status})')
    except urllib.error.HTTPError as error:
        assert error.code==404,(label,'unexpected static report response',error.code)
    print('PASS report design is not statically downloadable',label)
print('PASS image security and separation checks')
