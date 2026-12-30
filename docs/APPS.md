# Um pixel decide se a janela abre

**No Weston, o qt5ct falhou a 800 × 625 e recebeu o primeiro callback a
800 × 626.** A janela pediu 626 de altura. O Weston recusou a geometria
que excedia a tela cheia por um pixel. O ACK estava presente.

Esse é um bom teste de atualização de um quiosque. Rode o app na menor
resolução suportada antes de distribuir a imagem. Se falhar, compare
a última geometria antes do commit com a configuração que o app confirmou.

## Reproduza em um minuto

Com Weston, Pixman, kiosk shell e qt5ct instalados, rode na pasta do projeto.

```sh
python3 -I tests/apps.py --app qt5ct --backend weston --limits > qt5ct.jsonl
```

O [teste](../tests/apps.py) cria um perfil temporário por execução. No
Fedora testado o comando retorna 1 porque uma das três alturas falha.
Para ver apenas os resultados sem o restante do protocolo, rode

```sh
python3 -c 'import json,sys
for line in sys.stdin:
    r=json.loads(line)
    print(r["output"], r["status"], r.get("hint",""))' < qt5ct.jsonl
```

## O que vimos em nove programas

[Registros completos](evidence/apps.jsonl) de 30/12/2026. Cada uma das
41 combinações teve o mesmo resultado em três tentativas. Em 123 execuções
houve 90 callbacks confirmados, 24 rejeições de geometria e 9 saídas do
foot antes de criar a janela. A bateria inclui resoluções escolhidas para
provocar falhas. Esses números não estimam uma taxa de falha em produção.

- **GNOME Calculator 51.1** falhou a 800 × 615 e passou a 800 × 616.
- **GNOME System Monitor 51.1** falhou a 800 × 479 e passou a 800 × 480.
- **qt5ct 1.9** falhou a 800 × 625 e passou a 800 × 626.
- **qt6ct 0.11** atualizou a geometria antes do commit e passou até a
  640 × 360. Comparar só o tamanho mínimo teria indicado um erro indevido.
- **foot 1.28.0** recebeu o callback no Cage. No Weston sem assento de
  entrada saiu com código 230. Sem o proxy, o próprio terminal informou
  ausência de assentos. O Doctor confirma a diferença entre
  [Cage](evidence/cage-doctor.json) e [Weston](evidence/weston-doctor.json).
- **FFplay 9.0.3** passou nas quatro configurações após uma correção no
  WayPrism. No Cage, o SDL descartou e recriou o papel de janela na mesma
  superfície antes do primeiro buffer. Confirmamos essa sequência sem o
  proxy. O teste anterior parava cedo com `window_closed`. O novo preserva
  a superfície e exige um ACK novo. No Weston a 640 × 360, o buffer de
  640 × 480 era válido. O tamanho lógico da janela era 640 × 360.
- **Thunar 4.20.10, pavucontrol 6.2 e LibreOffice Writer 26.8.4.1** passaram
  nos quatro cenários. O Writer usou GTK 3 com perfil inicializado antes de
  cada execução. No teste exploratório, `soffice.bin` saiu com 81 no primeiro
  uso de um perfil vazio em ambos os ambientes. Reutilizar esse perfil no
  segundo compositor faria a ordem dos testes parecer uma incompatibilidade.

Em todos os 24 erros de geometria, o servidor indicou
`xdg_wm_base.invalid_surface_state` (4) após `commit.buffer`. A confirmação
veio da geometria enviada e do limite de tela cheia no mesmo registro.
Os três pares de alturas também foram conferidos sem o WayPrism com
`WAYLAND_DEBUG=client` em sessões privadas. Os programas saíram com 1 na
menor altura e receberam o callback na maior. As alturas podem mudar
com tema, fontes e versão.

## Onde aplicar

1. **Quiosques e terminais de atendimento.** O [kiosk shell do Weston](https://wayland.pages.freedesktop.org/weston/toc/kiosk-shell.html)
   coloca as janelas em tela cheia. O [check-in da UbuCon Korea](https://events.canonical.com/event/47/contributions/382/)
   usou Ubuntu Frame, Flutter e Raspberry Pi. É um exemplo de implantação em
   que vale validar a resolução física e os requisitos do app antes do evento.
2. **Regressões em sistemas embarcados.** No [Cog #419](https://github.com/Igalia/cog/issues/419)
   uma geometria 1024 × 768 ultrapassou a altura configurada de 720.
   O [Cog #489](https://github.com/Igalia/cog/issues/489) descreve um caso
   com DMA-BUF, fora da cobertura atual. O teste de geometria implícita
   garante que o WayPrism preserve o erro sem inferir dimensões a partir
   de pixels quando o cliente não informa a geometria lógica.
3. **Monitores de larguras diferentes.** O [SDDM #1900](https://github.com/sddm/sddm/issues/1900)
   relata largura 3840 para um limite de 1920. Acrescentamos um teste
   independente que excede só a largura. Ele não exige alterar a tela de login.

São referências externas. Não executamos Cog, SDDM, Ubuntu Frame ou o
quiosque do evento. O teste local mede a primeira janela XDG/SHM.
Não valida os pixels, áudio, documentos, interação ou funcionamento posterior.

## Bateria completa

```sh
python3 -I tests/test_wayprism.py
./wayprism doctor --backend cage --require wl_seat
./wayprism doctor --backend weston --require wl_seat
python3 -I tests/apps.py --small --limits --repeat 3 > apps.jsonl
```

O teste de apps é opcional. Sem `--app` ele usa os nove executáveis
nos caminhos do Fedora. Use `--app` repetidamente para selecionar os
disponíveis. `--backend cage` permite testar só no Cage. Cada linha do
JSONL contém app, tentativa e resultado. Código 0 indica sucesso geral,
1 registra pelo menos uma verificação negativa e 2 indica erro de ambiente.
Aqui a exigência de `wl_seat` no Weston e a bateria de apps retornaram 1.

Configurações comuns em cada app foram Cage e Weston a 1280 × 720, mais
Weston a 800 × 480 e 640 × 360. Os cinco cenários adicionais cobrem os
limites acima, contando 800 × 480 uma única vez por app. Cada execução
usa display privado, diretório de trabalho vazio, configuração temporária
e renderização por software. O FFplay recebe vídeo sintético sem áudio.
O pavucontrol é iniciado sem servidor de áudio. Não é um sandbox.

Fedora 45 x86-64, Python 3.15.3, Cage 0.3.1, Weston 15.0.2, libwayland
1.26.0, GTK 3.24.52 e 4.24.2, Qt 5.15.18 e 6.12.1, sdl2-compat 2.32.76
e SDL 3.4.22. Weston veio de RPMs assinados extraídos temporariamente.

## Beta 3 · isolamento e Sway

A [nova bateria](evidence/sandbox-apps.jsonl) tem 24 execuções separadas
do estudo anterior. Rodamos cada um de oito programas uma vez no Cage
0.3.1, Weston 15.0.2 e Sway 1.12. Os três usam Pixman neste teste.
Cage e Sway compartilham wlroots 0.20.2. Sway usa uma configuração
mínima de janelas e Weston usa tela cheia.

```sh
python3 -I tests/apps.py --backend all --sandbox > sandbox-apps.jsonl
```

No Fedora 45 com Bubblewrap 0.13.1, o campo `sandbox` registrou
`active` nas 24 execuções. Houve oito callbacks no Cage, oito no Sway
e sete no Weston. O foot saiu com código 230 no Weston sem assento.
Por isso o comando acima retornou 1. O teste do pavucontrol cobre a
janela com um endereço de áudio privado sem servidor. O Writer fica fora
dessa bateria porque seu teste prepara um perfil externo.

Na [comparação adicional com qt5ct](evidence/qt5ct-sandbox.md), somente
o Weston a 800 × 625 recusou o primeiro commit. Com 800 × 626, os três
chegaram ao callback. Os tamanhos dos outros dois compositores não mudaram.

A regressão local compara o mesmo processo dentro e fora do isolamento.
Verifica arquivo de teste, diretório de trabalho, variável privada, conexão
TCP ao loopback do host e namespaces de rede e de processos. Os ambientes
de CI em contêiner podem impedir namespaces aninhados. Confira os testes
marcados como ignorados. Para exigir isolamento na suíte, use
`WAYPRISM_TEST_SANDBOX=1 python3 -I tests/test_wayprism.py`.
