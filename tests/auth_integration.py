"""Integration checks against the synthetic Laravel-compatible session schema."""
import http.cookiejar, os, urllib.error, urllib.parse, urllib.request

base=os.environ.get('BIRT_TEST_URL','http://127.0.0.1:18088').rstrip('/')
ctx=os.environ.get('BIRT_CONTEXT_PATH','birt-reports').strip('/')
prefix='' if ctx in ('','ROOT') else '/'+ctx
valid={'__sid':'valid-session-synthetic','__userid':'20','__tenantid':'10','__user_uuid':'user-hash-synthetic','__tenant_uuid':'tenant-hash-synthetic'}
report={'__report':'example_simple.rptdesign','paramString':'my parameter','paramInteger':'2','paramList':'2'}
def opener(): return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(op,path,params=None):
 url=base+prefix+path
 if params: url+='?'+urllib.parse.urlencode(params,doseq=True)
 try:
  with op.open(url,timeout=30) as r:return r.status,r.headers.get_content_type(),r.read()
 except urllib.error.HTTPError as e:return e.code,e.headers.get_content_type(),e.read()
for path in ['/','/frameset','/run','/preview','/download','/document','/output','/extract']:
 status,_,_=call(opener(),path,report); assert status==401,(path,status)
print('PASS no-session coverage for viewer/engine endpoints')
invalid=[{'__sid':'does-not-exist'}, {'__sid':'expired-session-synthetic'}, {'__sid':"valid-session-synthetic' OR '1'='1"}, {'__userid':'21'}, {'__tenantid':'30','__tenant_uuid':'other-tenant-hash'}, {'__user_uuid':'tampered-user'}, {'__tenant_uuid':'tampered-tenant'}]
for changes in invalid:
 q={**report,**valid,**changes}; status,_,_=call(opener(),'/frameset',q); assert status==401,(tuple(changes),status)
duplicates=[{'__sid':['valid-session-synthetic','does-not-exist']},
 {'__userid':['20','21']},{'__tenantid':['10','30']},
 {'__user_uuid':['user-hash-synthetic','tampered']},
 {'__tenant_uuid':['tenant-hash-synthetic','tampered']}]
for duplicate in duplicates:
 q={**report,**valid,**duplicate}; status,_,_=call(opener(),'/frameset',q); assert status==401,(tuple(duplicate),status)
print('PASS invalid/expired/injected/mismatched and duplicate identity claims rejected')
# A normally percent-encoded Laravel session id must decode to the same validated id.
encoded=urllib.parse.urlencode({**report,'__userid':'20','__tenantid':'10','__user_uuid':'user-hash-synthetic','__tenant_uuid':'tenant-hash-synthetic'})
raw=base+prefix+'/frameset?'+encoded+'&__sid=%76alid-session-synthetic'
try:
 with urllib.request.urlopen(raw,timeout=30) as response: status=response.status
except urllib.error.HTTPError as e: status=e.code
assert status==200,('URL-encoded session id',status)
print('PASS URL-encoded session id compatibility')
client=opener(); status,_,body=call(client,'/frameset',{**report,**valid}); assert status==200 and b'Birt' in body
status,mime,pdf=call(client,'/run',{**report,'__format':'pdf'}); assert status==200 and mime=='application/pdf' and pdf.startswith(b'%PDF-')
print('PASS validated session persists to subsequent direct run and PDF export')
status,_,_=call(client,'/run',{**report,'__userid':'21','__format':'pdf'}); assert status==401,('subsequent identity tampering',status)
status,mime,pdf=call(client,'/run',{**report,'__format':'pdf'}); assert status==200 and mime=='application/pdf' and pdf.startswith(b'%PDF-')
other=opener();status,_,_=call(other,'/run',{**report,'__format':'pdf'});assert status==401,('cross-session cookie isolation',status)
print('PASS subsequent claim tampering and unauthenticated cross-session access rejected')
