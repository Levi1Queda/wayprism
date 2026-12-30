# WayPrism e Doctor

[Início](../README.pt-BR.md) · [CI](CI.md) · [Diagnóstico](DIAGNOSTICO.md)

## Ambiente

Use Linux com Python 3.9 ou mais recente e suporte a sockets Unix e passagem
de descritores. A validação local usou Fedora 45 x86-64 com Python 3.15.3.
Nenhum pacote pip é necessário.

- **Sessão selecionada** — `run` e `doctor` sem opções de compositor usam
  `WAYLAND_DISPLAY`. Se o nome for relativo, procuram o socket em
  `XDG_RUNTIME_DIR`. O nome padrão é `wayland-0`. O processo pode abrir uma
  janela no seu desktop.
- **Cage privado** — use `--headless` ou `--backend cage`. Requer Cage com
  wlroots headless e Pixman. O teste local usou Cage 0.3.1.
- **Sway privado** — use `--backend sway`. Requer Sway com wlroots e
  Pixman. O WayPrism solicita 1280 × 720 com Xwayland desativado.
  O Sway usa uma configuração temporária sem os atalhos e comandos
  de inicialização do usuário.
- **Weston privado** — use `--backend weston`. Requer Weston com backend
  headless, Pixman e `kiosk-shell.so`. O teste local usou Weston 15.0.2.
  O modo quiosque solicita tela cheia.

Confira os executáveis disponíveis com `python3 --version`,
`command -v cage` e `command -v weston`. O app e seu toolkit também precisam
estar presentes. Apenas os [testes de desenvolvimento](ARQUITETURA.md)
compilam um cliente de referência em C.

## Doctor

```sh
./wayprism doctor
./wayprism doctor --backend cage --require wl_seat
./wayprism doctor --backend weston --require wl_compositor:4 --json
```

O Doctor consulta as interfaces anunciadas até a resposta de sincronização.
Não abre janela, não solicita entrada e não verifica se há um teclado físico.
Se houver várias instâncias da mesma interface, usa a maior versão anunciada.

A base exige versão 1 de `wl_compositor`, `wl_shm` e `xdg_wm_base`.
Acrescente `--require NOME` ou `--require NOME:VERSÃO` quantas vezes precisar.
Vale a maior versão solicitada. Por exemplo, para um app que depende de área
de transferência e de um assento de entrada, rode

```sh
./wayprism doctor --headless --require wl_data_device_manager --require wl_seat
```

- `OK` indica versão suficiente.
- `INFO` informa uma ausência opcional. Por padrão isso inclui `wl_seat`,
  `wl_data_device_manager`, `wp_viewporter` e `wp_fractional_scale_manager_v1`.
- `FAIL` indica requisito ausente ou versão insuficiente.

O [Weston local](evidence/weston-doctor.json) falhou quando exigimos
`wl_seat`. O [Cage](evidence/cage-doctor.json) anunciou a versão 9.
Em um quiosque sem dispositivos de entrada, exija essa interface apenas
se o aplicativo precisar dela.

## Acompanhar um processo

```sh
./wayprism run --headless --timeout 10 -- foot -c /dev/null -S -H /usr/bin/true
./wayprism --backend weston --weston-size 800x480 --json -- ./meu-app
```

O verbo `run` é opcional. Ponha as opções do WayPrism antes de `--` e o
executável com seus argumentos depois. Use um app que abra a própria conexão
em primeiro plano. O WayPrism não se conecta a janelas existentes.

- `--timeout` aceita segundos, inclusive frações, maiores que zero e até 60.
  O padrão é 5 por etapa de espera. A inicialização do compositor tem prazo
  próprio de 5 segundos. A duração total pode ser maior.
- `--weston-size` aceita largura e altura de 1 a 4096, separadas por `x`.
  Padrão de 1280x720. Essa opção só muda o Weston.
- `--json` escreve um documento na saída padrão. Veja [campos e códigos](CI.md).

Para conferir a sintaxe local, rode `./wayprism --help`,
`./wayprism doctor --help` e `./wayprism ci --help`.
