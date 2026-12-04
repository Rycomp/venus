#!/usr/bin/env bash
# Venus private WireGuard overlay bootstrap for Ubuntu/Debian.
# Installs a private device-to-device network only; it does not route internet traffic.
set -Eeuo pipefail

WG_DIR="/etc/wireguard"
WG_IF="wg0"
WG_CONF="${WG_DIR}/${WG_IF}.conf"
CLIENT_DB="${WG_DIR}/venus-clients.tsv"
ENDPOINT_FILE="${WG_DIR}/venus-endpoint"
DEFAULT_PORT="51820"
VPN_NET="10.77.0.0/24"
SERVER_IP="10.77.0.1"

die() { echo "ERROR: $*" >&2; exit 1; }
need_root() { [[ "${EUID}" -eq 0 ]] || die "Run with sudo: sudo $0 $*"; }
valid_port() { [[ "$1" =~ ^[0-9]+$ ]] && (( 1 <= 10#$1 && 10#$1 <= 65535 )); }
safe_name() { [[ "$1" =~ ^[A-Za-z0-9_-]{1,32}$ ]]; }

install_server() {
  need_root install
  [[ ! -e "$WG_CONF" ]] || die "$WG_CONF already exists. Use add-client instead."
  . /etc/os-release
  case "${ID:-}" in ubuntu|debian) ;; *) die "This installer supports Ubuntu and Debian only." ;; esac

  command -v apt-get >/dev/null || die "apt-get is required."
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y wireguard iptables

  read -r -p "Public IP address or DNS name for this server: " endpoint
  [[ "$endpoint" =~ ^[A-Za-z0-9.-]+$ ]] || die "Enter a valid public IPv4 address or DNS hostname."
  read -r -p "WireGuard UDP port [${DEFAULT_PORT}]: " port
  port="${port:-$DEFAULT_PORT}"
  valid_port "$port" || die "Invalid UDP port."

  install -d -m 700 "$WG_DIR"
  umask 077
  server_private="$(wg genkey)"
  server_public="$(printf '%s' "$server_private" | wg pubkey)"

  cat > "$WG_CONF" <<EOF
[Interface]
Address = ${SERVER_IP}/24
ListenPort = ${port}
PrivateKey = ${server_private}
SaveConfig = false
PostUp = iptables -A FORWARD -i %i -o %i -j ACCEPT
PostDown = iptables -D FORWARD -i %i -o %i -j ACCEPT
EOF
  chmod 600 "$WG_CONF"
  printf '%s\n' "$endpoint:${port}" > "$ENDPOINT_FILE"
  chmod 600 "$ENDPOINT_FILE"
  touch "$CLIENT_DB"
  chmod 600 "$CLIENT_DB"

  # Enable forwarding only between peers on this private overlay.
  cat > /etc/sysctl.d/99-venus-wireguard.conf <<'EOF'
net.ipv4.ip_forward=1
EOF
  sysctl --system >/dev/null
  if command -v ufw >/dev/null && ufw status 2>/dev/null | grep -q "Status: active"; then
    ufw allow "${port}/udp"
  fi

  systemctl enable --now "wg-quick@${WG_IF}"
  echo
  echo "Venus WireGuard server is running."
  echo "Server public key: ${server_public}"
  echo "Open UDP ${port} in your cloud firewall/security group as well as the host firewall."
  echo "This is a private overlay only: no internet gateway or default-route tunnel is configured."
  echo
  read -r -p "Name for the first client device: " client_name
  add_client "$client_name"
}

add_client() {
  need_root add-client
  [[ -f "$WG_CONF" && -f "$ENDPOINT_FILE" ]] || die "Run install first."
  local name="$1"
  safe_name "$name" || die "Client name must be 1-32 letters, numbers, underscores or hyphens."
  grep -Fq "${name}"$'\t' "$CLIENT_DB" && die "That client name already exists."

  local used ip client_private client_public server_public endpoint
  used="$(cut -f2 "$CLIENT_DB" 2>/dev/null || true)"
  ip=""
  for last in $(seq 2 254); do
    candidate="10.77.0.${last}"
    if ! grep -Fxq "$candidate" <<< "$used"; then ip="$candidate"; break; fi
  done
  [[ -n "$ip" ]] || die "No free client addresses remain."

  umask 077
  client_private="$(wg genkey)"
  client_public="$(printf '%s' "$client_private" | wg pubkey)"
  server_public="$(awk -F ' = ' '/^PrivateKey = / {print $2}' "$WG_CONF" | wg pubkey)"
  endpoint="$(cat "$ENDPOINT_FILE")"

  cat >> "$WG_CONF" <<EOF

[Peer]
# Venus client: ${name}
PublicKey = ${client_public}
AllowedIPs = ${ip}/32
EOF
  wg set "$WG_IF" peer "$client_public" allowed-ips "${ip}/32"
  printf '%s\t%s\t%s\n' "$name" "$ip" "$client_public" >> "$CLIENT_DB"

  local output="/root/venus-client-${name}.conf"
  cat > "$output" <<EOF
[Interface]
PrivateKey = ${client_private}
Address = ${ip}/32

[Peer]
PublicKey = ${server_public}
Endpoint = ${endpoint}
AllowedIPs = ${VPN_NET}
PersistentKeepalive = 25
EOF
  chmod 600 "$output"
  echo "Created client profile: $output"
  echo "Transfer it securely to the authorised device (for example, over SSH), import it into WireGuard, then delete the server-side copy."
  echo "The client can reach only the Venus private subnet; internet traffic is not routed through this tunnel."
}

remove_client() {
  need_root remove-client
  [[ -f "$CLIENT_DB" ]] || die "No client registry exists."
  local name="$1" entry ip public_key marker temporary
  safe_name "$name" || die "Invalid client name."
  entry="$(awk -F '\\t' -v n="$name" '$1 == n {print $2 "\\t" $3}' "$CLIENT_DB")"
  [[ -n "$entry" ]] || die "Client not found: $name"
  IFS=  command -v wg >/dev/null || die "WireGuard is not installed."
  wg show "$WG_IF"
  echo
  echo "Registered Venus clients:"
  if [[ -s "$CLIENT_DB" ]]; then cut -f1,2 "$CLIENT_DB"; else echo "(none)"; fi
}

case "${1:-}" in
  install) install_server ;;
  add-client) [[ $# -eq 2 ]] || die "Usage: sudo $0 add-client CLIENT_NAME"; add_client "$2" ;;
  remove-client) [[ $# -eq 2 ]] || die "Usage: sudo $0 remove-client CLIENT_NAME"; remove_client "$2" ;;
  status) need_root status; show_status ;;
  *) echo "Venus WireGuard server"; echo "Usage: sudo $0 {install|add-client NAME|remove-client NAME|status}"; exit 2 ;;
esac
\\t' read -r ip public_key <<< "$entry"

  wg set "$WG_IF" peer "$public_key" remove
  marker="# Venus client: $name"
  temporary="$(mktemp)"
  awk -v marker="$marker" '
    function flush_block() {
      if (block != "" && !drop) printf "%s", block
      block = ""
      drop = 0
    }
    /^\\[Peer\\]/ { flush_block(); block = $0 ORS; next }
    block != "" {
      block = block $0 ORS
      if ($0 == marker) drop = 1
      next
    }
    { print }
    END { flush_block() }
  ' "$WG_CONF" > "$temporary"
  install -m 600 "$temporary" "$WG_CONF"
  rm -f "$temporary"
  awk -F '\\t' -v n="$name" '$1 != n' "$CLIENT_DB" > "${CLIENT_DB}.tmp"
  install -m 600 "${CLIENT_DB}.tmp" "$CLIENT_DB"
  rm -f "${CLIENT_DB}.tmp"
  systemctl restart "wg-quick@${WG_IF}"
  echo "Revoked client '$name' (${ip})."
}

show_status() {
  command -v wg >/dev/null || die "WireGuard is not installed."
  wg show "$WG_IF"
  echo
  echo "Registered Venus clients:"
  if [[ -s "$CLIENT_DB" ]]; then cut -f1,2 "$CLIENT_DB"; else echo "(none)"; fi
}

case "${1:-}" in
  install) install_server ;;
  add-client) [[ $# -eq 2 ]] || die "Usage: sudo $0 add-client CLIENT_NAME"; add_client "$2" ;;
  status) need_root status; show_status ;;
  *) echo "Venus WireGuard server"; echo "Usage: sudo $0 {install|add-client NAME|status}"; exit 2 ;;
esac
