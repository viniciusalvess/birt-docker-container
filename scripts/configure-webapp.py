#!/usr/bin/env python3
import sys
import xml.etree.ElementTree as ET
import os, shlex
ET.register_namespace('', 'http://java.sun.com/xml/ns/j2ee')
ET.register_namespace('xsi', 'http://www.w3.org/2001/XMLSchema-instance')

path, folder = sys.argv[1:]
tree = ET.parse(path)
root = tree.getroot()
ns = {'j': 'http://java.sun.com/xml/ns/j2ee'}
param = next((p for p in root.findall('j:context-param', ns)
              if p.findtext('j:param-name', default='', namespaces=ns) == 'BIRT_VIEWER_WORKING_FOLDER'), None)
if param is None:
    raise SystemExit('Required BIRT_VIEWER_WORKING_FOLDER context-param missing')
param.find('j:param-value', ns).text = folder
props={}
for token in shlex.split(os.environ.get('JAVA_OPTS','')):
    if token.startswith('-D') and '=' in token:
        k,v=token[2:].split('=',1); props[k]=v
for pname, value in [('BIRT_VIEWER_LOCALE',os.environ.get('BIRT_VIEWER_LOCALE',props.get('BIRT_VIEWER_LOCALE'))),
                     ('BIRT_VIEWER_TIMEZONE',os.environ.get('BIRT_VIEWER_TIMEZONE',props.get('BIRT_VIEWER_TIMEZONE')))]:
    if value is not None:
        params=[p for p in root.findall('j:context-param',ns) if p.findtext('j:param-name',default='',namespaces=ns)==pname]
        if len(params)!=1: raise SystemExit(f'Required {pname} context-param missing or duplicated')
        params[0].find('j:param-value',ns).text=value
if __import__('os').environ.get('BIRT_VARIANT', 'standard') == 'custom':
    refs = [r for r in root.findall('j:resource-ref', ns)
            if r.findtext('j:res-ref-name', default='', namespaces=ns) == 'jdbc/birtdbcontext']
    if not refs:
        ref = ET.SubElement(root, '{%s}resource-ref' % ns['j'])
        for tag, value in [('res-ref-name','jdbc/birtdbcontext'),('res-type','javax.sql.DataSource'),('res-auth','Container')]:
            ET.SubElement(ref, '{%s}%s' % (ns['j'],tag)).text = value
    elif len(refs) > 1:
        raise SystemExit('Duplicate jdbc/birtdbcontext resource-ref in web.xml')
    props={}
    for token in shlex.split(os.environ.get('JAVA_OPTS','')):
        if token.startswith('-D') and '=' in token:
            k,v=token[2:].split('=',1); props[k]=v
    auth=os.environ.get('BIRT_USE_SESSION_ID',props.get('useSessionId','false')).lower()=='true'
    if auth:
        existing=[f for f in root.findall('j:filter',ns) if f.findtext('j:filter-name',default='',namespaces=ns)=='BirtSessionAuthorizationFilter']
        if not existing:
            f=ET.Element('{%s}filter'%ns['j'])
            ET.SubElement(f,'{%s}filter-name'%ns['j']).text='BirtSessionAuthorizationFilter'
            ET.SubElement(f,'{%s}filter-class'%ns['j']).text='com.viniciusalvess.birt.SessionAuthorizationFilter'
            filters=root.findall('j:filter',ns)
            root.insert(list(root).index(filters[-1])+1,f)
            fm=ET.Element('{%s}filter-mapping'%ns['j'])
            ET.SubElement(fm,'{%s}filter-name'%ns['j']).text='BirtSessionAuthorizationFilter'
            ET.SubElement(fm,'{%s}url-pattern'%ns['j']).text='/*'
            mappings=root.findall('j:filter-mapping',ns)
            if mappings: root.insert(list(root).index(mappings[-1])+1,fm)
            else:
                pos=next((i for i,x in enumerate(root) if x.tag.endswith('listener')),len(root))
                root.insert(pos,fm)
tree.write(path, encoding='UTF-8', xml_declaration=True)
check = ET.parse(path).getroot()
assert any(p.findtext('j:param-name', default='', namespaces=ns) == 'BIRT_VIEWER_WORKING_FOLDER'
           and p.findtext('j:param-value', default='', namespaces=ns) == folder
           for p in check.findall('j:context-param', ns)), 'working folder update did not verify'
