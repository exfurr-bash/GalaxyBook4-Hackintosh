# Histórico de inicialização no Galaxy Book4

[Projeto](../README.md) · [APFS e MSU 1130](MSU-1130.md)

Os ensaios ocorreram no NP750XGJ-KG3BR com OpenCore 1.0.8 DEBUG. A sequência
abaixo descreve a evolução do perfil. As configurações antigas com identidade
privada e os dumps brutos ficaram fora do Git.

## Da leitura do kernel à interface gráfica

| Ensaio | Alteração e resultado observado |
| --- | --- |
| 1 | Com OpenHfsPlus, a última linha foi `Trying 64-bit XNU hook` em `BootKernelExtensions.kc`. A imagem já estava em RAM e o LED apagado não confirmou falha de leitura. |
| 2 | Com HfsPlus.efi, o OpenCore leu o kernel e injetou as extensões. A tela física permaneceu em `EXITBS:START`. |
| 3 | USB direto no notebook, SetupVirtualMap ativo e ReleaseUsbOwnership desligado. A última linha visível permaneceu igual. |
| 4 | DevirtualiseMmio desligado, com as seis regiões MMIO preservadas. O log registrou slide 32 no intervalo 0 a 62. |
| 5 | Ajuste de topologia para o i5-1335U. O kernel passou de EXITBS e exibiu mensagens do VirtualSMC e de ACPI. |
| 6 | A referência a HS10 foi adiada na DSDT. A recuperação abriu a interface gráfica. Este é o perfil [recovery](../profiles/recovery.example.plist). |
| 7 | A inclusão de itlwm e ItlwmCLI permitiu conectar a AX201 e baixar o instalador. Perfil [wifi](../profiles/wifi.example.plist). |

No QEMU/KVM com OVMF, a troca para HfsPlus.efi permitiu avançar em 1,2 s
e iniciar o kernel. A VM parou por ausência de STAS, campo presente no
firmware físico. O registro do OpenCore pode terminar em `EXITBS:START`
mesmo quando o kernel continua. O erro de abertura de `OS.dmg.root_hash`
nessa fase também apareceu num teste que passou da etapa.

O firmware oferece 12 processadores lógicos. O campo EBX[23:16] de CPUID.1
informou capacidade 64, enquanto a implementação de ProvideCurrentCpuInfo
testada usou 128. O perfil ajustou esse campo para 128 mantendo o EAX
Comet Lake. Esses valores indicam capacidade de endereçamento. A máquina
tem 10 núcleos físicos. Referência de comparação no
[XPS 13 Plus](https://github.com/JulioNectar/Hackintosh-XPS13Plus-IrisXe-Tahoe/blob/main/docs/STATUS.md#e-cores).

O diagnóstico ACPI com [ACPICA 20160930](https://github.com/acpica/acpica/tree/R09_30_16)
reproduziu uma falha ao abrir o escopo HS10 antes da declaração condicional.
No simulador, o carregamento passou de 6 para 16 tabelas após a alteração
em `defer_hs10()`. Os métodos KPTS, KWAK e BTSC mantiveram os corpos
originais. As oito tabelas dinâmicas do Linux ficaram fora da contagem.

## Instalador interno e memória

O primeiro teste no SSD parou visualmente em `launchd logging initialized`.
Uma diferença de 16 KiB em itlwm no USB foi corrigida e a cópia foi verificada.
Não foi estabelecida relação causal com esse travamento.

O teste seguinte usou `Target=3`, atalhos de teclado e o modo gráfico.
A NVRAM registrou um kernel panic em `vm_free_delayed_pages` após 7,52 s,
com a mensagem `pmap_recycle_page: page 0x2ab385000 is referenced`.
Esse dado não comprova defeito na RAM.

O ensaio com `delay_above_gb=0` parou visualmente em EXITBS. O panic anterior
continuava na NVRAM e não havia registro novo. O perfil
[installer](../EFI/OC/config.example.plist) usa `-v keepsyms=1 debug=0x100 maxmem=7168`.
Com o limite de 7 GiB o instalador completou a preparação. A causa do panic
anterior ainda não foi isolada. O limite permanece experimental.

Os perfis de recuperação usam `Target=67`, que inclui o log em arquivo no
USB. O perfil de instalação usa `Target=3`, com saída no console e sem
gravação contínua no pendrive. O erro final foi identificado nos registros
do instalador no volume APFS Update. Veja o [relatório MSU 1130](MSU-1130.md).
