# Environment and JVM settings

| Setting | Default | Applies | Purpose / security |
|---|---|---|---|
| `BIRT_CONTEXT_PATH` | `ROOT` | all | `ROOT` or one path segment, e.g. `birt-reports`; no nesting/traversal. |
| `BIRT_HTTPS_MODE` | image profile | all | `production` reports HTTPS/secure on connector 8080; `development` reports HTTP. Does not enable TLS. |
| `BIRT_REPORT_DIR` | `/usr/local/tomcat/webapps/ROOT/report` in custom images | custom | Optional absolute report root, independent of `BIRT_CONTEXT_PATH`. Example: `/opt/birt/reports`. It is written as `BIRT_VIEWER_WORKING_FOLDER` in the deployed web.xml. |
| `BIRT_VIEWER_WORKING_FOLDER` | `/usr/local/tomcat/webapps/ROOT/report` in custom images | custom | Backward-compatible alias/override for the BIRT report root. `BIRT_REPORT_DIR` takes precedence if both are set. Existing ROOT volume mounts work unchanged under ROOT and named contexts. |
| `JAVA_OPTS` | empty | custom | JVM flags; legacy `-Ddb.*` and `-DuseSessionId` contract retained. Never print values containing credentials. |
| `DB_SERVER`, `DB_PORT`, `DB_USERNAME`, `DB_PASSWORD`, `DB_DATABASE` | unset | custom | Runtime JNDI DB settings. Keep credentials in secret/env files, not build args. |
| `DB_JNDI_NAME` | `jdbc/birtdbcontext` | custom | JNDI resource name. |
| `DB_DRIVERCLASS` | unset | custom | Driver class, e.g. MySQL or Firebird. |
| `DB_TYPE` | unset | custom | `mysql` or `firebirdsql`. |
| `BIRT_USE_SESSION_ID` | `false` unless legacy `-DuseSessionId=true` | custom | Enables the Jakarta session filter; `true` or `false`. Missing/invalid sessions and DB errors are denied when enabled. |
| `BIRT_VIEWER_LOCALE` | upstream default | all | Viewer/report locale such as `en_US` or `pt_BR`. |
| `BIRT_VIEWER_TIMEZONE` | upstream default | all | Viewer timezone context parameter. |
| `-Dbirt.session.lifetime.seconds` | `7200` | custom auth | Max age of Laravel `sessions.last_activity`; range 60–604800 seconds. Align with the application. |
| `TZ` | base image | all | Container timezone; pass an IANA timezone such as `America/Los_Angeles`. |

Legacy locale JVM options remain supported: `-Duser.country=BR -Duser.language=pt -Duser.locale=pt_BR -DBIRT_VIEWER_LOCALE=pt_BR`. The `pt_BR` browser date, XLSX text, and synthetic PDF accented text have passed on the custom image.

Authentication contract is `-DuseSessionId=true` or `BIRT_USE_SESSION_ID=true` plus existing request values `__sid`, `__tenantid`, `__userid`, `__user_uuid`, and `__tenant_uuid`. The filter uses `jdbc/birtdbcontext`; database/session topology must match. It authenticates identity/membership but does not replace report-level permission checks or tenant row predicates.
