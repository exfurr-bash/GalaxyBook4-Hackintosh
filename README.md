# Galaxy Book4 · OpenCore e macOS Tahoe

**Samsung NP750XGJ-KG3BR (750XGK)** · Intel Core i5-1335U · Iris Xe A7A1 · 8 GB

A recuperação gráfica do macOS Tahoe abriu neste Galaxy Book4. O Wi-Fi Intel
AX201 funcionou durante o download. **A instalação no SSD ainda falha** ao
validar o volume do sistema, com o erro `MSU 1130`. Não há confirmação de um
desktop funcional ou de aceleração gráfica.

[Gerar a EFI](#gerar-a-efi) · [Preparar o USB](docs/RECUPERACAO.md) · [Histórico](docs/TESTES.md) · [Diagnóstico MSU 1130](docs/MSU-1130.md) · [Componentes](docs/COMPONENTES.md)

## Estado dos testes

| Componente | Resultado nesta máquina |
| --- | --- |
| UEFI e OpenCore 1.0.8 DEBUG | Menu e recuperação gráfica confirmados |
| Teclado e USB | Teclado PS/2 e pendrive em uso. Mapa de portas provisório |
| Intel AX201 | Conexão na recuperação por itlwm e ItlwmCLI |
| SSD SK hynix BC901 | Detectado. Dois volumes APFS verificados pelo Utilitário de Disco |
| macOS 26.7.5, build 25G450 | Duas preparações completas e sete falhas na validação do volume |
| Iris Xe, 1920 × 1080 | Imagem na recuperação. Metal e aceleração sem teste |
| Touchpad, áudio, Ethernet, Bluetooth, bateria e suspensão | Sem confirmação de funcionamento no macOS |

O ajuste ACPI foi feito para a BIOS **P11CFP.025.251116.HQ** deste modelo.
Confira a placa e a versão da BIOS antes de testar em outro notebook. Não
substitua a EFI do disco interno. Mantenha uma forma independente de iniciar
seu sistema atual e um backup dos dados.

## Gerar a EFI

Use Linux x86_64, Python 3.10 ou mais recente, Git, curl e `iasl` do ACPICA.
O gerador roda como usuário comum. Ele baixa as dependências originais com
versões e hashes fixos, compila as SSDTs e executa o `ocvalidate`.

```bash
git clone https://github.com/exfurr-bash/GalaxyBook4-Hackintosh.git
cd GalaxyBook4-Hackintosh
python3 build.py --profile wifi
```

O resultado fica em **`out/wifi/USB/`**. Para obter a imagem de recuperação
da Apple e conectar a rede, leia [Recuperação no pendrive](docs/RECUPERACAO.md).
O gerador não formata, monta ou altera discos.

| Perfil | Comando | Uso |
| --- | --- | --- |
| Recuperação | `python3 build.py --profile recovery` | Primeiro perfil que abriu a interface, sem itlwm |
| Wi-Fi | `python3 build.py --profile wifi` | Recuperação com AX201, console e logs do OpenCore no USB |
| Instalador | `python3 build.py --profile installer` | Último teste, com Wi-Fi, atalhos e `maxmem=7168`. Reproduz o cenário com falha |

Sem argumentos, o gerador seleciona `installer`. Cada perfil usa sua própria
pasta em `out/`. Uma nova execução preserva a identidade local e recusa
sobrescrever uma saída editada.

> **Privacidade.** A pasta [EFI](EFI/) é uma referência parcial para revisão.
> Não a copie diretamente para o pendrive. O gerador monta a árvore completa,
> incluindo drivers externos e a identidade privada, em `out/<perfil>/USB/`.
> Os exemplos públicos têm serial, MLB e UUID vazios e ROM zerada. Nunca envie
> a pasta `out/`, o seu `config.plist`, credenciais ou logs brutos.

## O que está no projeto

- [ACPI](ACPI/) contém as fontes das quatro SSDTs. [EFI/OC/ACPI](EFI/OC/ACPI/) contém as tabelas compiladas.
- [Configuração do instalador](EFI/OC/config.example.plist) e [perfis anteriores](profiles/) permitem comparar os testes sem expor dados da máquina.
- [build.py](build.py) monta o OpenCore e o mapa USB. [wifi.py](wifi.py) adiciona a AX201.
- [Scripts da recuperação](scripts/) conectam o Wi-Fi e verificam o par de volumes de teste.
- [Histórico técnico](docs/TESTES.md) reúne os testes de inicialização, ACPI e memória.
- [Relatório de falha](docs/MSU-1130.md) detalha as tentativas de instalação, as evidências e as perguntas em aberto.

Para conferir os três perfis a partir de um clone limpo, execute
`python3 tests/check.py`. O teste gera saídas locais e não inicializa o macOS.

## Contribuições

Ao relatar um teste, inclua modelo exato, BIOS, perfil, versão do macOS, última
etapa concluída e a mensagem curta de erro. Revise o texto para remover dados
pessoais. Não publique dumps de NVRAM, serial, UUID, endereço MAC ou senha.
Consulte as [fontes e licenças](docs/COMPONENTES.md) antes de redistribuir arquivos.

Este projeto é experimental e independente da Apple, da Samsung e do projeto XeGfx.
