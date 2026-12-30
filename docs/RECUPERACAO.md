# Recuperação no pendrive

[Voltar ao projeto](../README.md) · [Histórico dos testes](TESTES.md)

## Montar os arquivos

Depois de gerar o perfil `wifi`, rode o utilitário incluído no pacote do
OpenCore a partir da raiz do projeto. Para outro perfil, ajuste o caminho de saída.

```bash
python3 out/macrecovery.py -b Mac-CFF7D910A743CAAF -m 00000000000000000 \
  -os latest -o out/wifi/USB/com.apple.recovery.boot download
```

Aguarde a confirmação `Image verification complete!`. A versão oferecida por
`latest` pode mudar. O primeiro pendrive de teste usou a recuperação 26.6.2
(25G83) e o instalador baixou 26.7.5 (25G450). A imagem de recuperação não é
o instalador completo. A instalação pode baixar mais de 20 GB.

Use um pendrive separado, identificado e com uma partição FAT32 chamada
`MACREC`. Faça backup antes de qualquer mudança. Confira o dispositivo por
tamanho, modelo e ponto de montagem com
`lsblk -o NAME,SIZE,MODEL,TRAN,FSTYPE,LABEL,MOUNTPOINTS`.
Copie o conteúdo de `out/wifi/USB/` para a raiz de uma partição vazia.
Não misture a pasta com outra EFI ou com a partição de inicialização do Linux.

```text
MACREC/
├── EFI/
│   ├── BOOT/BOOTx64.efi
│   └── OC/
│       ├── ACPI/
│       ├── Drivers/
│       ├── Kexts/
│       ├── OpenCore.efi
│       └── config.plist
├── com.apple.recovery.boot/
│   ├── BaseSystem.chunklist
│   └── BaseSystem.dmg
├── ItlwmCLI
├── ItlwmCLI-LICENSE.txt
├── verificar
└── wifi
```

No perfil `recovery` os arquivos do Wi-Fi ficam de fora. Confira a cópia,
ejete o dispositivo com segurança e conecte-o direto à porta USB-A do notebook.
Abra o menu temporário com **F10**, escolha o pendrive UEFI e selecione
**MACREC (external) (dmg)** no OpenCore. O menu aguarda a seleção manual.
Para voltar ao Linux, use a entrada de firmware que inicia seu GRUB diretamente.

## AX201 na recuperação

1. Abra **Utilitários → Terminal**. Execute `sh /Volumes/MACREC/wifi`.
   Se o caminho não existir, confira `ls /Volumes` e `diskutil list external`.
   Monte a partição FAT32 do pendrive pelo Utilitário de Disco, se necessário.
2. No ItlwmCLI, ative o rádio com `power on` se necessário e execute
   `connect "nome da rede" "senha"`. A senha aparece na tela. Evite fotos e
   não use o comando de salvar credenciais.
3. Após conectar, digite `e` e pressione Enter. O script consulta a página
   de conectividade da Apple. O driver apresenta a rede como Ethernet.
   Repita a conexão se iniciar outra sessão de recuperação.

## Verificar APFS

O comando `sh /Volumes/MACREC/verificar` executa `diskutil verifyVolume`
apenas se encontrar um único par `MACOS89 - Data` e `MACOS89` no mesmo
contêiner. Esses nomes pertencem ao teste. Se estiverem ausentes ou
ambíguos, o script para. Ele não executa reparo nem formatação. O registro
`apfs-check.*` fica no USB e pode conter identificadores privados.

## Limite dos testes

O instalador no SSD aparece como **macOS Installer**. A recuperação interna
aparece como **Recovery**. Neste equipamento o instalador chegou à preparação
do sistema, mas reiniciou ao tentar validar o volume. Se a contagem se
repetir, preserve os registros. Repetir o download e os reinícios não resolveu
[o erro MSU 1130](MSU-1130.md). Não apague o disco em resposta a esse erro.

Referência de preparação da mídia no [guia Linux do Dortania](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/linux-install.html).
