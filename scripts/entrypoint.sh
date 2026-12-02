#!/bin/sh
set -eu
raw=${BIRT_CONTEXT_PATH:-ROOT}
case "$raw" in /) context=ROOT;; /*) context=${raw#/};; *) context=$raw;; esac
if [ "$context" != ROOT ]; then
  case "$context" in ''|.*|*..*|*[!A-Za-z0-9_-]*) echo "Invalid BIRT_CONTEXT_PATH: use ROOT or one safe path segment" >&2; exit 64;; esac
fi
profile=${BIRT_HTTPS_MODE:-production}
case "$profile" in production|development) ;; *) echo "BIRT_HTTPS_MODE must be production or development" >&2; exit 64;; esac
working=${BIRT_VIEWER_WORKING_FOLDER:-/opt/birt/reports}
if [ "$context" = ROOT ] && [ -d /usr/local/tomcat/webapps/ROOT/report ] && [ -z "${BIRT_VIEWER_WORKING_FOLDER:-}" ]; then
  working=/usr/local/tomcat/webapps/ROOT/report
fi
export BIRT_VIEWER_WORKING_FOLDER="$working"
export BIRT_VARIANT="${BIRT_VARIANT:-standard}"
rm -rf /opt/birt/deploy/current
mkdir -p /opt/birt/deploy/current
cp -a /opt/birt/template/. /opt/birt/deploy/current/
python3 /usr/local/bin/configure-birt /opt/birt/deploy/current/WEB-INF/web.xml "$working"
mkdir -p "$working"
if [ "$context" = ROOT ]; then descriptor=ROOT.xml; else descriptor="$context.xml"; fi
mkdir -p /usr/local/tomcat/conf/Catalina/localhost
python3 /usr/local/bin/configure-tomcat "/usr/local/tomcat/conf/Catalina/localhost/$descriptor" "$profile"
exec catalina.sh run
