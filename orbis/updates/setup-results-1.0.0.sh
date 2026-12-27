#!/usr/bin/env bash
# ORBIS 4.23 · results mount 1.0.0. Run in Git Bash.
set -euo pipefail
hub=${1:-hanz@HUB2.local}
action=${2:-install}
[[ $hub =~ ^hanz@[a-zA-Z0-9.-]+$ && $action =~ ^(install|remove)$ ]] || exit 2
mkdir -p "$HOME/ORBIS-AI"
record(){ printf '%s results=1.0.0 action=%s event=%s\n' "$(date -u +%FT%TZ)" "$action" "$1" >>"$HOME/ORBIS-AI/update.log"; }
record start
trap 'rc=$?; record "failed code=$rc"; exit "$rc"' ERR
program=$(cat <<'REMOTE'
set -eu
[ "$(hostname -s)" = HUB2 ] && [ "$(id -un)" = hanz ] || exit 2
unit=hanzhub-dashboard2.service
systemctl is-active --quiet "$unit"
if [ "$1" = install ]; then
  wd=$(systemctl show "$unit" -p WorkingDirectory --value)
  if [ ! -f "$wd/dashboard_lidar.py" ]; then wd=/opt/hanzhub/dashboard/runtime-abd6f63; fi
  grep -q "def orbis_results(" "$wd/dashboard_lidar.py" || { echo "Chybí ORBIS 4.23.";exit 3; }
  test -r /home/hanz/.local/share/compute/results || { echo "Compute results nenalezeny."; exit 4; }
fi
echo "HUB2 · úprava přístupu k výsledkům, případné heslo sudo zadej v terminálu."
sudo /bin/bash -s -- "$1" <<'ROOT'
set -euo pipefail
unit=hanzhub-dashboard2.service
src=/home/hanz/.local/share/compute/results
dst=/run/orbis-compute/results
dir=/etc/systemd/system/$unit.d
file=$dir/95-orbis-results.conf
exec 8>/run/orbis-results-setup.lock
flock -n 8
[[ ! -L "$dir" && ! -L "$file" ]]
mkdir -p "$dir"
[[ $(stat -c %u "$dir") == 0 && -z $(find "$dir" -maxdepth 0 -perm /022 -print) ]]
tmp=$(mktemp "$dir/.orbis-XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
cat >"$tmp" <<'CONF'
# ORBIS results 1.0.0
[Service]
Environment=COMPUTE_HOME=/run/orbis-compute
BindReadOnlyPaths=-/home/hanz/.local/share/compute/results:/run/orbis-compute/results:norbind
CONF
chmod 644 "$tmp"
prop(){ systemctl show "$unit" -p "$1" --value; }
verify(){
  local pid
  systemctl is-active --quiet "$unit" || return 1
  pid=$(prop MainPID)
  [[ $pid =~ ^[1-9][0-9]*$ && $(prop ProtectHome) == yes ]] || return 1
  grep -Fq " $dst ro," "/proc/$pid/mountinfo" || return 1
  tr "\0" "\n" <"/proc/$pid/environ" | grep -Fx "COMPUTE_HOME=/run/orbis-compute" >/dev/null || return 1
  [[ "$src" -ef "/proc/$pid/root$dst" ]] || return 1
}
old=0
if [[ -e "$file" ]];then
  cmp -s "$file" "$tmp" || { echo "Odlišná konfigurace, beze změn.";exit 5; }
  old=1
fi
if [[ $1 == install ]];then
  [[ $(prop User) == hanz && $(prop ProtectHome) == yes && -d $src && $(realpath -e "$src") == "$src" ]] || { echo "Nečekané nastavení služby nebo zdroje."; exit 6; }
  if ((old)) && verify;then echo "Přístup již ověřen."; exit 0; fi
elif ((!old));then echo "Konfigurace již odstraněna.";exit 0
fi
rollback(){
  rc=$?
  trap - EXIT
  set +e
  echo "Ověření selhalo, vracím konfiguraci dashboardu."
  if ((old));then install -m644 "$tmp" "$file";else rm -f -- "$file";fi
  rm -f -- "$tmp"
  systemctl daemon-reload && systemctl restart "$unit" && systemctl is-active "$unit"
  exit "$rc"
}
trap rollback EXIT
if [[ $1 == install ]];then install -m644 "$tmp" "$file";else rm -f -- "$file";fi
systemctl daemon-reload
systemctl restart "$unit"
sleep 4
systemctl is-active --quiet "$unit"
if [[ $1 == install ]];then
  verify
  echo "HUB2 · adresář Compute připojen jen pro čtení · ProtectHome=yes"
else echo "HUB2 · připojení Compute odstraněno."
fi
trap - EXIT
rm -f -- "$tmp"
ROOT
REMOTE
)
# Keep stdin attached to the terminal for sudo. The script is literal, not a local file on HUB2.
encoded=$(printf %s "$program" | base64 | tr -d '\r\n')
ssh -tt -o ConnectTimeout=10 "$hub" "bash -c \"\$(printf %s $encoded | base64 -d)\" orbis $action"
record completed
