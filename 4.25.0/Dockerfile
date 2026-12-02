ARG TOMCAT_IMAGE=tomcat:11.0.29-jdk21-temurin-noble@sha256:06185715374f3f61789566da172a9d38a002da5a6fc946c6b05493df10dfbe13
FROM ${TOMCAT_IMAGE}
ARG BIRT_VERSION=4.25.0
ARG BIRT_VARIANT=standard
ARG BIRT_PROFILE=production
ARG TOMCAT_VERSION=11.0.29
LABEL org.opencontainers.image.title="Eclipse BIRT Runtime" \
      org.opencontainers.image.version="${BIRT_VERSION}" \
      io.viniciusalvess.birt.tomcat="${TOMCAT_VERSION}" \
      io.viniciusalvess.birt.variant="${BIRT_VARIANT}" \
      io.viniciusalvess.birt.profile="${BIRT_PROFILE}"
RUN apt-get update && apt-get install -y --no-install-recommends python3 fonts-dejavu-core fonts-dejavu-extra \
 && rm -rf /var/lib/apt/lists/*
COPY 4.25.0/build/extracted/WebViewerExample/ /opt/birt/template/
RUN printf '<%%@ page contentType="text/plain;charset=UTF-8" %%>ok\n' > /opt/birt/template/healthz.jsp
COPY scripts/entrypoint.sh /usr/local/bin/birt-entrypoint
COPY scripts/configure-webapp.py /usr/local/bin/configure-birt
COPY scripts/configure-tomcat.py /usr/local/bin/configure-tomcat
COPY scripts/verify-custom-dependencies.py /usr/local/bin/verify-custom-dependencies
ARG CUSTOM_INPUT_HASH=unspecified
RUN --mount=type=bind,source=custom/${BIRT_VERSION}/jdbc,target=/tmp/custom-jdbc,ro \
    --mount=type=bind,source=custom/${BIRT_VERSION}/webapp,target=/tmp/custom-webapp,ro \
    --mount=type=bind,source=custom/${BIRT_VERSION}/src,target=/tmp/custom-src,ro \
    --mount=type=bind,source=custom/${BIRT_VERSION}/dependencies.json,target=/tmp/custom-dependencies.json,ro \
    printf '%s\n' "${CUSTOM_INPUT_HASH}" >/tmp/custom-input-hash \
 && chmod 0755 /usr/local/bin/birt-entrypoint /usr/local/bin/configure-birt \
 && chmod 0755 /usr/local/bin/configure-tomcat \
 && mkdir -p /opt/birt/reports /opt/birt/deploy \
 && if [ "${BIRT_VARIANT}" = "custom" ]; then python3 /usr/local/bin/verify-custom-dependencies /tmp/custom-jdbc /tmp/custom-dependencies.json; cp /tmp/custom-jdbc/*.jar /usr/local/tomcat/lib/; cp -a /tmp/custom-webapp/. /opt/birt/template/; mkdir -p /opt/birt/template/WEB-INF/classes; javac --release 21 -cp '/usr/local/tomcat/lib/*' -d /opt/birt/template/WEB-INF/classes $(find /tmp/custom-src -name '*.java'); fi \
 && rm -f /tmp/custom-input-hash
ENV BIRT_CONTEXT_PATH=ROOT BIRT_HTTPS_MODE=${BIRT_PROFILE} BIRT_VARIANT=${BIRT_VARIANT}
EXPOSE 8080
HEALTHCHECK --interval=20s --timeout=5s --start-period=60s --retries=5 CMD python3 -c "import os,urllib.request; p=os.environ.get('BIRT_CONTEXT_PATH','ROOT'); p='' if p in ('ROOT','/') else '/'+p.strip('/'); urllib.request.urlopen('http://127.0.0.1:8080'+p+'/healthz.jsp',timeout=4)"
ENTRYPOINT ["/usr/local/bin/birt-entrypoint"]
