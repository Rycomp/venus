# Venus WireGuard private network server

This folder contains a real WireGuard data-plane installer for an Ubuntu/Debian
Linux server. It creates a private overlay using `10.77.0.0/24`. It does **not**
create Wi-Fi and does **not** route general internet traffic through the server.
Clients can communicate with the server and other enrolled clients on the
private subnet.

## What you need

- A Linux server you own or are authorised to administer (Ubuntu 22.04/24.04 or Debian).
- A public IPv4 address or DNS name.
- Permission to open one inbound UDP port (default 51820) in the server firewall
  and the cloud provider's firewall/security group.
- WireGuard for the client device. On Windows, install the official WireGuard app.
- A parent/guardian should help with any cloud account, hosting agreement or payment.

There is no guaranteed permanently free cloud server. This repository cannot
create or pay for a cloud VM. You can test the desktop app and API locally for
free, but an always-on public server depends on a host you arrange.

## Install the server

Copy `venus-wireguard.sh` to your Ubuntu/Debian server, then run:

```bash
chmod +x venus-wireguard.sh
sudo ./venus-wireguard.sh install
```

The installer:
1. Installs WireGuard and iptables.
2. Creates the server keypair locally and stores the private key in
   `/etc/wireguard/wg0.conf` (root-only permissions).
3. Configures `wg0` as `10.77.0.1/24`.
4. Enables forwarding only from `wg0` back to `wg0`, so VPN peers can reach
   one another. It does not configure NAT or a default route.
5. Starts WireGuard and creates the first client profile.

Also open UDP 51820 (or the port you selected) in the provider firewall. The
script opens it in UFW if UFW is active.

## Add more devices

```bash
sudo ./venus-wireguard.sh add-client laptop
sudo ./venus-wireguard.sh add-client desktop
sudo ./venus-wireguard.sh remove-client desktop
sudo ./venus-wireguard.sh status
```

Each client gets a unique address and a profile at
`/root/venus-client-NAME.conf`. Transfer the profile securely to that device,
import it into the official WireGuard client, and delete the server-side copy
after transfer. A profile contains a private key: never commit it, post it, or
send it in a public chat. Revoke a device with `sudo ./venus-wireguard.sh remove-client NAME`. This removes
the peer from the running interface and persistent configuration.

## Connect Venus on Windows

1. Install the official WireGuard for Windows client.
2. Transfer the generated `.conf` securely to your Windows PC.
3. In Venus, open **Connections**, choose **WireGuard**, select the profile and
   save it.
4. Start the session. Windows may ask for administrator approval.
5. Check the WireGuard app's tunnel status and test access to another authorised
   peer's `10.77.0.x` address.

The existing Venus desktop app manages an imported WireGuard profile; the
control-plane API's enrolment tokens are not WireGuard keys and do not provision
peers automatically.

## Network and safety scope

- This is a private device-to-device overlay, not public Wi-Fi or an internet
  sharing service.
- Client `AllowedIPs` is limited to `10.77.0.0/24`; no `0.0.0.0/0` route is set.
- Use only on devices and networks you own or are authorised to administer.
  Do not use it to bypass school, workplace or organisation network rules.
- Keep the server private key and client profiles secret. Back up
  `/etc/wireguard` securely.
- Before public deployment, review firewall rules, updates, access control,
  monitoring and hosting costs. This early installer has not had an independent
  security audit.
