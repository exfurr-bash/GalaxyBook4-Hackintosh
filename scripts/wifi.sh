#!/bin/sh
# Run in macOS Recovery with: sh /Volumes/MACREC/wifi
set -eu
umask 077
work=$(mktemp -d /tmp/macrec.XXXXXXXX)
trap 'rm -f "$work/ItlwmCLI" "$work/ItlwmCLI.settings.json"; rmdir "$work"' EXIT
cp "$(dirname "$0")/ItlwmCLI" "$work/ItlwmCLI"
chmod 700 "$work/ItlwmCLI"
echo 'Use connect "nome da rede" "senha" dentro do ItlwmCLI.'
echo 'A senha aparece na tela. Evite fotos. Digite e para sair após conectar.'
"$work/ItlwmCLI"
if command -v curl >/dev/null 2>&1; then
    echo 'Verificando o acesso à Apple...'
    if curl -fsS --max-time 10 --retry 1 https://captive.apple.com/hotspot-detect.html | grep -q 'Success'; then
        echo 'Conexão com a Apple confirmada.'
        exit 0
    fi
fi
echo 'Não foi possível confirmar a conexão. Teste https://www.apple.com no Safari.'
