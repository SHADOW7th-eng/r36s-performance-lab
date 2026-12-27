#!/bin/bash
# Copyright (c) 2026 Shadow (SHADOW7th-eng)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
# Install native Options > Corvino menu. No changes to ES configuration or boot.
set -eu
self="$0"
[ "$(id -u)" = 0 ] || exec sudo -n /bin/bash "$self" "$@"
base=/roms/ports/Corvino
log=/roms/ports/CORVINO_menu_install.txt
[ "$(findmnt -rn -o SOURCE --target /roms)" = /dev/mmcblk2p1 ] || exit 1
systemctl is-active --quiet corvino-dualsd.service || exit 1
exec 3>&1
exec >"$log" 2>&1
date
fail() { echo "STOP: $*"; echo "ERRO: $*" >&3; sync; sleep 5; exit 1; }
path=$(python3 - <<'PY'
import xml.etree.ElementTree as ET
from pathlib import Path
p=Path('/etc/emulationstation/es_systems.cfg')
r=ET.parse(p).getroot()
found=[s for s in r.findall('system') if s.findtext('name')=='options']
if len(found)!=1: raise SystemExit('Options system not uniquely found')
s=found[0]
if '.sh' not in (s.findtext('extension') or '').split(): raise SystemExit('Options does not accept shell scripts')
print((s.findtext('path') or '').rstrip('/'))
PY
) || fail "configuracao Options nao reconhecida"
[ "$path" = /opt/system ] || fail "caminho Options inesperado: $path"
[ -d "$path/Advanced" ] && [ -d "$path/Tools" ] || fail "estrutura Advanced/Tools nao encontrada"
echo "OPTIONS PATH OK $path"
[ -s "$base/CORVINO_Foco_Automatico.sh" ] || fail "atualizador ausente"
bash -n "$base/CORVINO_Foco_Automatico.sh" || fail "sintaxe atualizador"
target="$path/Corvino"
if [ -e "$target" ]; then
 [ -f "$target/Atualizar Foco.sh" ] && grep -Fq 'CORVINO_NATIVE_MENU_V1' "$target/Atualizar Foco.sh" || fail "pasta existente nao reconhecida"
 echo "MENU CORVINO JA INSTALADO" >&3; sync; sleep 4; exit 0
fi
stage=$(mktemp -d "$path/.corvino-menu.XXXXXX") || fail "stage"
chmod 755 "$stage"
make_entry() {
 name="$1"; file="$2"
 [ -s "$base/$file" ] && bash -n "$base/$file" || fail "script ausente ou invalido: $file"
 cat >"$stage/$name.sh" <<ENTRY
#!/bin/bash
# CORVINO_NATIVE_MENU_V1
set -eu
target='$base/$file'
if [ ! -s "\$target" ]; then echo "TF2 ou script indisponivel"; sleep 4; exit 1; fi
exec /bin/bash "\$target" "\$@"
ENTRY
 chmod 755 "$stage/$name.sh"
 bash -n "$stage/$name.sh" || fail "atalho invalido"
}
make_entry "Atualizar Foco" CORVINO_Foco_Automatico.sh
make_entry "Battlefront - Foco Manual" CORVINO_Battlefront_Foco.sh
make_entry "Black - Foco Manual" CORVINO_Black_Foco.sh
cat >"$stage/Diagnostico do Sistema.sh" <<'DIAG'
#!/bin/bash
# CORVINO_NATIVE_MENU_V1
set -u
base=/roms/ports/Corvino
[ "$(id -u)" = 0 ] || exec sudo -n /bin/bash "$0" "$@"
[ "$(findmnt -rn -o SOURCE --target /roms)" = /dev/mmcblk2p1 ] || exit 1
mkdir -p "$base/logs"
log=$(mktemp "$base/logs/system-XXXXXXXX.log") || exit 1
{
 date -Is
 uname -a
 echo "=== MEMORY ==="; grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo
 cat /proc/swaps
 echo "=== FOCUS ==="; sha256sum -c /usr/local/share/corvino-auto-focus/installed.sha256
 echo "=== GRAPHICS ==="; ls -l /dev/dri /dev/video* 2>/dev/null || :
 command -v ldconfig >/dev/null && ldconfig -p | grep -Ei 'vulkan|mali|rockchip|libEGL' || :
 if command -v vulkaninfo >/dev/null; then timeout 15 vulkaninfo --summary 2>&1 || :; else echo "vulkaninfo not installed (not proof of no Vulkan)"; fi
 echo "=== N64 ==="; find /opt /usr/local/lib /usr/lib -maxdepth 4 -type f \( -iname '*mupen*' -o -iname '*parallel*n64*' \) -print 2>/dev/null | head -n 100
 echo "=== USB ==="; command -v lsusb >/dev/null && lsusb || :
 echo "=== DRM ==="; for f in /sys/class/drm/*/status; do [ -r "$f" ] && printf '%s %s\n' "$f" "$(cat "$f")"; done
} >"$log" 2>&1
sync
echo "DIAGNOSTICO SALVO"
sleep 5
DIAG
chmod 755 "$stage/Diagnostico do Sistema.sh"
bash -n "$stage/Diagnostico do Sistema.sh" || fail "diagnostico invalido"
# Keep stock Advanced/Tools unchanged; publish only our new directory.
mv -T "$stage" "$target" || fail "instalacao"
ls -l "$target"
echo "MENU CORVINO INSTALADO"
echo "MENU CORVINO INSTALADO - REINICIE O MENU" >&3
sync
sleep 5
