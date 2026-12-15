#!/bin/bash
set -Eeuo pipefail
trap 'echo "Falló la instalación en la línea $LINENO" >&2' ERR
export HOME=/root
export DEBIAN_FRONTEND=noninteractive
ip=$1
image=$2
release=$3
mode=$4
cd /opt
exec 9>/run/sf-deploy.lock
flock -w 30 9
rollback(){
  if docker inspect sf-old >/dev/null 2>&1; then
    docker rm -f sf >/dev/null 2>&1 || true
    docker rename sf-old sf
    docker start sf
  fi
}
if [ "$mode" = rollback ]; then rollback; exit 0; fi
if [ "$mode" = commit ]; then
  docker rm -f sf-old >/dev/null 2>&1 || true
  docker image prune -af --filter 'until=24h'
  exit 0
fi
cloud-init status --wait >/dev/null || [ "$?" = 2 ]
if ! systemctl is-active --quiet sf-hour.timer; then
  echo "El temporizador no está activo" >&2
  exit 1
fi
if [ ! -e /opt/sf-ready ]; then
  apt-get -o DPkg::Lock::Timeout=180 update -qq
  apt-get -o DPkg::Lock::Timeout=180 install -y --no-install-recommends docker.io nginx amazon-ecr-credential-helper snapd curl
  systemctl enable --now docker nginx snapd.socket
  if ! [ -x /snap/bin/certbot ]; then snap install certbot --classic; fi
  /snap/bin/certbot --version
  mkdir -p /root/.docker /var/www/challenge /opt/sf-data
  chown 10001:10001 /opt/sf-data
  echo '{"credsStore":"ecr-login"}' > /root/.docker/config.json
  touch /opt/sf-ready
fi
site=/etc/nginx/sites-available/default
if [ "$(cat /opt/sf-ip 2>/dev/null || true)" != "$ip" ] || [ ! -s /etc/letsencrypt/live/sf/fullchain.pem ]; then
  cat > "$site" <<'HTTP'
server {
  listen 80 default_server;
  location /.well-known/acme-challenge/ { root /var/www/challenge; }
  location / { return 503; }
}
HTTP
  nginx -t && systemctl reload nginx
  /snap/bin/certbot certonly --webroot -w /var/www/challenge --non-interactive --agree-tos --register-unsafely-without-email --preferred-profile shortlived --cert-name sf --ip-address "$ip" --force-renewal --deploy-hook 'systemctl reload nginx'
  cat > "$site" <<'HTTPS'
limit_req_zone $binary_remote_addr zone=demo:2m rate=10r/s;
server {
  listen 80 default_server;
  location /.well-known/acme-challenge/ { root /var/www/challenge; }
  location / { return 301 https://__PUBLIC_IP__$request_uri; }
}
server {
  listen 443 ssl default_server;
  ssl_certificate /etc/letsencrypt/live/sf/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/sf/privkey.pem;
  add_header X-Content-Type-Options nosniff;
  add_header X-Frame-Options DENY;
  client_max_body_size 256k;
  location / {
    limit_req zone=demo burst=25 nodelay;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto https;
    proxy_pass http://127.0.0.1:8000;
  }
}
HTTPS
  sed -i "s/__PUBLIC_IP__/$ip/" "$site"
  nginx -t && systemctl reload nginx
  echo "$ip" >/opt/sf-ip
else
  /snap/bin/certbot renew --quiet --cert-name sf --deploy-hook 'systemctl reload nginx'
fi
if [ "$mode" = deploy ]; then
  docker pull "$image"
  if docker inspect sf >/dev/null 2>&1; then
    docker rm -f sf-old >/dev/null 2>&1 || true
    docker stop sf
    docker rename sf sf-old
  fi
  trap 'echo "Falló la activación en la línea $LINENO" >&2; rollback' ERR
  docker run -d --name sf --restart unless-stopped --memory 420m --pids-limit 120 --read-only --tmpfs /tmp:rw,noexec,size=32m --cap-drop ALL --security-opt=no-new-privileges -v /opt/sf-data:/data -e "RELEASE=$release" -p 127.0.0.1:8000:8000 "$image"
else
  docker start sf
fi
for attempt in {1..60}; do
  if curl --max-time 3 -fsS http://127.0.0.1:8000/health 2>/dev/null; then
    exit 0
  fi
  if [ "$(docker inspect -f '{{.State.Running}}' sf)" != true ]; then break; fi
  sleep 2
done
echo 'El servicio no alcanzó el estado saludable' >&2
docker inspect -f '{{.State.Status}} exit={{.State.ExitCode}}' sf >&2
if [ "$mode" = deploy ]; then rollback; fi
exit 1
