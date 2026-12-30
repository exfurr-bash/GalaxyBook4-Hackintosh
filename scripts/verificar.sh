#!/bin/sh
# No Terminal da Recuperação do macOS, use sh /Volumes/MACREC/verificar
set -efu
umask 077
export LC_ALL=C

verify_pair() {
    listing=$(diskutil list) || return 1
    system_id=
    data_id=
    # O número do disco muda entre a recuperação do USB e o instalador.
    while read -r index kind type name rest; do
        [ "$kind $type $name" = "APFS Volume MACOS89" ] || continue
        # Com globbing desativado, separe apenas as colunas restantes.
        set -- $rest
        case $# in
            3) role=system ;;
            5) [ "$1 $2" = "- Data" ] || continue
               role=data
               shift 2 ;;
            *) continue ;;
        esac
        case $3 in
            disk[0-9]*s[0-9]*) ;;
            *) continue ;;
        esac
        case ${3#disk} in *[!0-9s]*) continue ;; esac
        if [ "$role" = system ]; then
            [ -z "$system_id" ] || { echo 'Há dois volumes MACOS89.'; return 1; }
            system_id=$3
        else
            [ -z "$data_id" ] || { echo 'Há dois volumes de dados MACOS89.'; return 1; }
            data_id=$3
        fi
    done <<EOF
$listing
EOF
    if [ -z "$system_id" ] || [ -z "$data_id" ] ||
       [ "${system_id%s*}" != "${data_id%s*}" ] || [ "$system_id" = "$data_id" ]; then
        echo 'Não identifiquei MACOS89 e MACOS89 - Data no mesmo contêiner APFS.'
        return 1
    fi
    result=0
    for volume in "$data_id" "$system_id"; do
        echo "Verificando $volume com diskutil verifyVolume"
        diskutil verifyVolume "$volume" || result=1
    done
    return "$result"
}

log=$(mktemp "$(dirname "$0")/apfs-check.XXXXXX") || {
    echo 'Não consegui criar o registro no pendrive.'
    exit 1
}
echo "Aguarde a verificação dos dois volumes. Registro em $log"
status=0
verify_pair >"$log" 2>&1 || status=$?
cat "$log"
if [ "$status" = 0 ]; then
    echo 'O diskutil verificou os dois volumes sem informar falha.'
else
    echo 'A verificação não terminou com sucesso. Guarde o registro.'
fi
echo "Resultado salvo em $log"
exit "$status"
