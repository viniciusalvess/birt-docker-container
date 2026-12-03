#!/usr/bin/env python3
import os, sys, shlex, xml.etree.ElementTree as ET
from pathlib import Path

descriptor, profile = sys.argv[1:]
context = ET.Element('Context', {'docBase':'/opt/birt/deploy/current', 'reloadable':'false'})
if os.environ.get('BIRT_VARIANT','standard') == 'custom':
    props={}
    for token in shlex.split(os.environ.get('JAVA_OPTS','')):
        if token.startswith('-D') and '=' in token:
            k,v=token[2:].split('=',1); props[k]=v
    def setting(env, prop, default=''):
        return os.environ.get(env, props.get(prop, default))
    name = setting('DB_JNDI_NAME','db.jndiname','jdbc/birtdbcontext')
    driver = setting('DB_DRIVERCLASS','db.driverclass').strip()
    typ = setting('DB_TYPE','db.type').lower()
    host, port = setting('DB_SERVER','db.server'), setting('DB_PORT','db.port')
    database = setting('DB_DATABASE','db.database')
    if driver and typ and host and port and database:
        if typ in ('mysql','mysql8'): url=f'jdbc:mysql://{host}:{port}/{database}?useUnicode=true&characterEncoding=UTF-8'
        elif typ in ('firebirdsql','firebird'): url=f'jdbc:firebirdsql://{host}:{port}/{database}?encoding=UTF8'
        else: raise SystemExit(f'Unsupported DB_TYPE: {typ}')
        ET.SubElement(context,'Resource', {'name':name,'auth':'Container','type':'javax.sql.DataSource',
            'factory':'org.apache.tomcat.jdbc.pool.DataSourceFactory','driverClassName':driver,'url':url,
            'username':setting('DB_USERNAME','db.username'),'password':setting('DB_PASSWORD','db.password'),
            'maxActive':'30','maxIdle':'10','maxWait':'10000','testOnBorrow':'true',
            'validationQuery':'SELECT 1' if typ.startswith('mysql') else 'SELECT 1 FROM RDB$DATABASE'})
Path(descriptor).parent.mkdir(parents=True,exist_ok=True)
ET.indent(context)
ET.ElementTree(context).write(descriptor,encoding='UTF-8',xml_declaration=True)

if profile not in ('production','development'): raise SystemExit('Invalid HTTPS profile')
server=Path('/usr/local/tomcat/conf/server.xml')
tree=ET.parse(server); root=tree.getroot()
if os.environ.get('BIRT_VARIANT','standard') == 'custom':
    hosts=[h for h in root.iter('Host') if h.get('name') == 'localhost']
    if len(hosts) != 1:
        raise SystemExit('Expected exactly one localhost Host in Tomcat server.xml')
    # A legacy report bind mount lives below webapps/ROOT. Keep Tomcat's
    # deployment appBase isolated and deploy BIRT only from its explicit
    # Context descriptor. The engine can read the legacy folder without
    # exposing it as a second public application.
    host=hosts[0]
    host.set('appBase','/opt/birt/isolated-appbase')
    host.set('autoDeploy','false')
    host.set('deployOnStartup','true')
    host.set('deployXML','true')
for conn in root.iter('Connector'):
    if conn.get('port') == '8080':
        if profile == 'production':
            conn.set('scheme','https')
            conn.set('secure','true')
            conn.set('proxyPort','443')
        else:
            conn.set('scheme','http')
            conn.set('secure','false')
            conn.attrib.pop('proxyPort',None)
        break
else: raise SystemExit('Expected Tomcat HTTP connector on port 8080 not found')
for valve in root.iter('Valve'):
    if valve.get('className','').endswith('AccessLogValve'):
        # %r includes the query string, which would record Laravel's __sid token.
        valve.set('pattern','%h %l %u %t %m %U %H %s %b')
tree.write(server,encoding='UTF-8',xml_declaration=True)
