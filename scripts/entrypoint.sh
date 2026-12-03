#!/bin/sh
set -eu
raw=${BIRT_CONTEXT_PATH:-ROOT}
case "$raw" in /) context=ROOT;; /*) context=${raw#/};; *) context=$raw;; esac
if [ "$context" != ROOT ]; then
  case "$context" in ''|.*|*..*|*[!A-Za-z0-9_-]*) echo "Invalid BIRT_CONTEXT_PATH: use ROOT or one safe path segment" >&2; exit 64;; esac
fi
profile=${BIRT_HTTPS_MODE:-production}
case "$profile" in production|development) ;; *) echo "BIRT_HTTPS_MODE must be production or development" >&2; exit 64;; esac
variant=${BIRT_VARIANT:-standard}
case "$variant" in standard|custom) ;; *) echo 'BIRT_VARIANT must be standard or custom' >&2; exit 64;; esac
legacy_report_dir=/usr/local/tomcat/webapps/ROOT/report
default_report_dir=/opt/birt/reports
if [ "$variant" = custom ]; then default_report_dir=$legacy_report_dir; fi
working=${BIRT_REPORT_DIR:-${BIRT_VIEWER_WORKING_FOLDER:-$default_report_dir}}
case "$working" in
  /*) ;;
  *) echo 'BIRT_REPORT_DIR (or BIRT_VIEWER_WORKING_FOLDER) must be an absolute path' >&2; exit 64;;
esac
case "$working" in *[![:print:]]*) echo 'BIRT_REPORT_DIR must not contain control characters' >&2; exit 64;; esac
if [ "$variant" = custom ]; then mkdir -p /opt/birt/isolated-appbase; fi
export BIRT_REPORT_DIR="$working"
export BIRT_VIEWER_WORKING_FOLDER="$working"
export BIRT_VARIANT="$variant"
rm -rf /opt/birt/deploy/current
mkdir -p /opt/birt/deploy/current
cp -a /opt/birt/template/. /opt/birt/deploy/current/
python3 /usr/local/bin/configure-birt /opt/birt/deploy/current/WEB-INF/web.xml "$working"
mkdir -p "$working"
if [ "$context" = ROOT ]; then descriptor=ROOT.xml; else descriptor="$context.xml"; fi
mkdir -p /usr/local/tomcat/conf/Catalina/localhost
python3 /usr/local/bin/configure-tomcat "/usr/local/tomcat/conf/Catalina/localhost/$descriptor" "$profile"
exec catalina.sh run
