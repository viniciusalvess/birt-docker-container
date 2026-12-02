"""Generate isolated report fixtures from the verified upstream example designs."""
import pathlib,sys
runtime=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '4.25.0/build/extracted/WebViewerExample')
out=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else 'testdata/reports')
out.mkdir(parents=True,exist_ok=True)
for name in ('example_simple.rptdesign','example_chart.rptdesign'):
    (out/name).write_bytes((runtime/name).read_bytes())
s=(runtime/'example_simple.rptdesign').read_text(encoding='utf-8')
portuguese_heading = "Rel" + chr(0xF3) + "rio sint" + chr(0xE9) + "tico: a" + chr(0xE7) + chr(0xE3) + "o, informa" + chr(0xE7) + chr(0xE3) + "o, portugu" + chr(0xEA) + "s"
s=s.replace('Congratulations!', portuguese_heading)
locale_footer=("Created on: <value-of>new Date()</value-of><br/>"
    "Number: <value-of>Packages.java.text.NumberFormat.getNumberInstance().format(12345.67)</value-of><br/>"
    "Currency: <value-of>Packages.java.text.NumberFormat.getCurrencyInstance().format(1234.56)</value-of>")
if 'Created on: <value-of>new Date()</value-of>' not in s: raise SystemExit('Portuguese locale fixture date-content precondition failed')
s=s.replace('Created on: <value-of>new Date()</value-of>', locale_footer)
(out/'portuguese.rptdesign').write_text(s,encoding='utf-8')
s=(runtime/'example_chart.rptdesign').read_text(encoding='utf-8')
s=s.replace('<property name="odaDriverClass">org.eclipse.birt.report.data.oda.sampledb.Driver</property>\n            <property name="odaURL">jdbc:classicmodels:sampledb</property>\n            <property name="odaUser">ClassicModels</property>','<property name="odaDriverClass">com.mysql.cj.jdbc.Driver</property>\n            <property name="odaJndiName">java:comp/env/jdbc/birtdbcontext</property>')
s=s.replace('select *\nfrom CLASSICMODELS.CUSTOMERS',"SELECT CUSTOMERNUMBER, CUSTOMERNAME, CONTACTLASTNAME, CONTACTFIRSTNAME, PHONE, ADDRESSLINE1, ADDRESSLINE2, CITY, STATE, POSTALCODE, COUNTRY, SALESREPEMPLOYEENUMBER, CREDITLIMIT FROM BIRT_CUSTOMERS")
if 'jdbc/birtdbcontext' not in s or 'FROM BIRT_CUSTOMERS' not in s: raise SystemExit('MySQL JNDI fixture generation precondition failed')
(out/'jndi_mysql_chart.rptdesign').write_text(s,encoding='utf-8')
firebird_sql=("SELECT CUSTOMERNUMBER, CUSTOMERNAME, CONTACTLASTNAME, CONTACTFIRSTNAME, "
    "PHONE, ADDRESSLINE1, ADDRESSLINE2, CITY, STATE, POSTALCODE, COUNTRY, "
    "SALESREPEMPLOYEENUMBER, CREDITLIMIT FROM BIRT_CUSTOMERS")
firebird=s.replace('com.mysql.cj.jdbc.Driver','org.firebirdsql.jdbc.FBDriver')
start=firebird.index('<xml-property name="queryText"><![CDATA[')+len('<xml-property name="queryText"><![CDATA[')
end=firebird.index(']]></xml-property>',start)
firebird=firebird[:start]+firebird_sql+firebird[end:]
(out/'jndi_firebird_chart.rptdesign').write_text(firebird,encoding='utf-8')
(out/'relative-resource.txt').write_text('synthetic report-relative resource\n',encoding='utf-8')
print(f'Generated synthetic report fixtures in {out}')
