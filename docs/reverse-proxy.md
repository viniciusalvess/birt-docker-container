# Reverse proxy

Direct local use: expose port 8080 and use `BIRT_CONTEXT_PATH=ROOT`. Same-domain path use: deploy with `BIRT_CONTEXT_PATH=birt-reports` and configure Nginx Proxy Manager Custom Location `/birt-reports`, scheme `http`, target container hostname, port `8080`. Preserve the full URI prefix; do not add a root `/webcontent/` route. Tomcat's native context gives BIRT `request.getContextPath()` so viewer links and static assets carry `/birt-reports`.

For a raw Nginx proxy, preserve the URI:

```nginx
location = /birt-reports { return 302 /birt-reports/; }
location ^~ /birt-reports/ {
  resolver 127.0.0.11 valid=10s ipv6=off;
  set $birt_backend birt-container-name:8080;
  proxy_pass http://$birt_backend;
  proxy_set_header Host $host;
  proxy_set_header X-Real-IP $remote_addr;
  proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  proxy_set_header X-Forwarded-Proto $scheme;
  proxy_read_timeout 300s;
}
```

The production image profile reports HTTPS/secure and development reports HTTP. The local integration suite passed a TLS Nginx proxy with native named context and re-created backend using Docker DNS resolution. This setting does not enable Tomcat TLS. Protect Tomcat from untrusted networks. Session-filter URLs and reports must not be publicly cached. Bypass Cloudflare caching for frameset, run, preview, AJAX, document, download and export paths; only apply a deliberate cache policy to viewer static assets.
