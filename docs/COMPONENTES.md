# Hardware e componentes

[Projeto](../README.md) · [Recuperação](RECUPERACAO.md)

## Configuração observada

| Item | Identificação |
| --- | --- |
| Notebook | Samsung Galaxy Book4 NP750XGJ-KG3BR, 750XGK |
| Firmware | P11CFP.025.251116.HQ, UEFI x86_64 |
| CPU | Intel Core i5-1335U, 2 núcleos de desempenho, 8 de eficiência, 12 threads |
| RAM | 8 GB, cerca de 7,4 GiB utilizáveis no Linux |
| GPU e tela | Iris Xe 8086:a7a1, painel eDP 1920 × 1080 |
| Armazenamento | SK hynix BC901 de 512 GB, contêiner de teste APFS de 89 GiB |
| Rede | Wi-Fi Intel AX201 8086:51f1, Bluetooth 8087:0026, Ethernet Realtek 10ec:8168 |
| Entrada e som | Teclado PS/2, touchpad BLTP7853 em PC00.I2C0.SPTP, codec ALC256 |
| Sistema de preparação | CachyOS x86_64 e GRUB independente do pendrive |

## Configuração específica da placa

O perfil de teste usa MacBookPro16,2 e a topologia descrita no
[histórico](TESTES.md). O gerador monta a configuração a partir do
`Sample.plist` do OpenCore. A pasta `EFI/` no Git é uma referência de auditoria.
Para alterar o resultado, edite o gerador ou as fontes em `ACPI/`.

- **EC-USBX** adapta a raiz do controlador a PC00.LPCB e preserva H_EC.
- **PLUG-ALT** declara CP00 a CP11 para os 12 processadores lógicos.
- **RTC** usa o campo STAS do firmware. **PNLF** declara a luz do painel em
  PC00.GFX0 sem escrever nos registradores.
- **HS10** contém uma referência antecipada ao Bluetooth na DSDT. A correção
  do gerador só corresponde à tabela DSDT LH43STAR de 519170 bytes e à
  sequência de 92 bytes analisada. Não publique a DSDT completa.
- **GalaxyUSB** é um mapa provisório para XHCI em 00:14.0, com HS02 a HS08,
  HS10, SS01 e SS03. O controlador TXHC permanece sem injeção. Faltam testes
  físicos de todas as portas e orientações USB-C.

As fontes de EC-USBX, PLUG-ALT e RTC derivam de `Docs/AcpiSamples/Source`
do OpenCore 1.0.8. RTC usa como base SSDT-AWAC-DISABLE. Os avisos 3168
do compilador para os objetos Processor de PLUG-ALT são esperados.

## Dependências fixadas

Os hashes SHA-256 usados na montagem estão em [build.py](../build.py)
e [wifi.py](../wifi.py). Os downloads passam pela conferência antes da
extração. Os arquivos em cache ficam em `out/cache/`.

| Origem | Função |
| --- | --- |
| [OpenCorePkg 1.0.8 DEBUG](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8) | Carregador X64, OpenRuntime, Sample.plist, ocvalidate, macserial e macrecovery |
| [OcBinaryData](https://github.com/acidanthera/OcBinaryData/blob/c2a98980d30e39a571a2843ab26aa8d2b9188094/Drivers/HfsPlus.efi) | Leitura da imagem de recuperação por HfsPlus.efi |
| [Lilu 1.7.2](https://github.com/acidanthera/Lilu/releases/tag/1.7.2) e [VirtualSMC 1.3.8](https://github.com/acidanthera/VirtualSMC/releases/tag/1.3.8) | Plugins e SMC |
| [VoodooPS2 2.3.7](https://github.com/acidanthera/VoodooPS2/releases/tag/2.3.7) | Controlador e plugin de teclado |
| [RealtekRTL8111 3.0.2](https://github.com/Mieze/RTL8111_driver_for_OS_X/releases/tag/v.3.0.2) | Rede cabeada, sem teste físico |
| [NVMeFix 1.1.3](https://github.com/acidanthera/NVMeFix/releases/tag/1.1.3) | Gerenciamento de energia NVMe |
| [itlwm 2.3.0](https://github.com/OpenIntelWireless/itlwm/releases/tag/v2.3.0) e [ItlwmCLI 1.0.0B](https://github.com/Calebh101/ItlwmCLI/releases/tag/v1.0.0B) | AX201 e interface de linha de comando |

O projeto nasceu durante testes no repositório
[XeGfx-intel-drivers](https://github.com/rodgod-rr/XeGfx-intel-drivers).
A EFI de recuperação não inclui esse driver. A presença de imagem na tela
não comprova aceleração gráfica. O touchpad também depende de trabalho
adicional. Referências para pesquisa são [VoodooI2C](https://github.com/VoodooI2C/VoodooI2C)
e [USBMap](https://github.com/corpnewt/USBMap).

## Distribuição

Os binários BOOTx64.efi, OpenCore.efi e OpenRuntime.efi da referência,
as adaptações das tabelas de exemplo e as configurações baseadas no
Sample.plist acompanham a [licença do OpenCorePkg](../licenses/OpenCorePkg.txt).
Os componentes obtidos dos demais projetos permanecem sujeitos aos termos
de seus respectivos autores. Este repositório não distribui o sistema da
Apple, imagens de recuperação, drivers proprietários ou backups pessoais.
