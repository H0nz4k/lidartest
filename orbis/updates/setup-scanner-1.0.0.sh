#!/usr/bin/env bash
set -euo pipefail
umask 077
mkdir -p "$HOME/.ssh" "$HOME/ORBIS-AI"
log(){ printf '%s setup-scanner=1.0.0 event=%s\n' "$(date -u +%FT%TZ)" "$1" >>"$HOME/ORBIS-AI/update.log"; }
trap 'log failed' ERR
log start
target=bird@lidar.local
probe='test "$(id -un)" = bird && grep -aq "^Raspberry Pi" /proc/device-tree/model && test -f "$HOME/.config/systemd/user/orbis-scan.service"'
batch=(ssh -o BatchMode=yes -o ConnectTimeout=8)
if ! "${batch[@]}" "$target" "$probe"; then
    key=$HOME/.ssh/orbis_lidar_ed25519
    if [[ ! -e $key && ! -e $key.pub ]]; then
        ssh-keygen -q -t ed25519 -N '' -C orbis-lidar -f "$key"
    fi
    pub=$(ssh-keygen -y -P '' -f "$key" | awk '{print $1" "$2}')
    [[ $pub =~ ^ssh-ed25519\ [A-Za-z0-9+/=]+$ ]]
    echo 'Jednorázové přihlášení ke skeneru'
    printf '%s\n' "$pub" | ssh -T -o ConnectTimeout=10 "$target" "set -eu; $probe || exit 3;"' 
        umask 077
        read -r pub
        mkdir -p ~/.ssh
        touch ~/.ssh/authorized_keys
        chmod 700 ~/.ssh
        chmod 600 ~/.ssh/authorized_keys
        grep -Fq -- "$pub" ~/.ssh/authorized_keys || printf "\nrestrict,pty %s\n" "$pub" >> ~/.ssh/authorized_keys'
    "${batch[@]}" -o IdentitiesOnly=yes -i "$key" "$target" "$probe"
    cfg=$HOME/.ssh/config
    if ! grep -Fxq '# ORBIS lidar 1.0.0' "$cfg" 2>/dev/null; then
        printf '\n# ORBIS lidar 1.0.0\nHost lidar.local\n    IdentityFile ~/.ssh/orbis_lidar_ed25519\n' >> "$cfg"
    fi
    "${batch[@]}" "$target" "$probe"
fi
log ssh_ok
rule=$(cat <<'RULE'
set -eu
dest=/etc/sudoers.d/99-orbis-reboot
test -x /usr/bin/systemctl
test -d /etc/sudoers.d
umask 077
tmp=$(mktemp /etc/sudoers.d/.orbis.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
printf '%s\n' 'bird ALL=(root) NOPASSWD: /usr/bin/systemctl reboot' > "$tmp"
chmod 0440 "$tmp"
visudo -cf "$tmp"
if [[ -e $dest || -L $dest ]]; then
    cmp "$tmp" "$dest" || exit 4
else
    ln "$tmp" "$dest"
    visudo -c || { rm -f "$dest"; exit 5; }
fi
RULE
)
printf -v quoted '%q' "$rule"
if ! "${batch[@]}" "$target" 'test -f /etc/sudoers.d/99-orbis-reboot && sudo -knl /usr/bin/systemctl reboot >/dev/null'; then
    "${batch[@]}" -tt "$target" "$probe && sudo /bin/bash -c $quoted"
fi
"${batch[@]}" "$target" 'test -f /etc/sudoers.d/99-orbis-reboot && sudo -knl /usr/bin/systemctl reboot >/dev/null'
log done
echo 'SSH funguje bez hesla. Oprávnění k restartu nalezeno. Skener zůstal zapnutý.'
