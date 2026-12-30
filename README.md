# WayPrism

Descubra em que ponto um app Wayland parou de abrir a primeira janela.
Copie o arquivo [wayprism](wayprism) para um projeto Linux com Python 3.9+
e rode os comandos abaixo. O aplicativo pode estar em qualquer linguagem.

## WayPrism · acompanhar um app

```sh
./wayprism --headless -- /usr/bin/foot -c /dev/null -S -H /usr/bin/true
```

Esse exemplo usa Cage e o terminal foot. Sem `--headless`, o comando usa
o display indicado por `WAYLAND_DISPLAY` e `XDG_RUNTIME_DIR`. Para testar
outro app, troque tudo depois de `--`. Se o arquivo perdeu a permissão de
execução, use `python3 -I wayprism` no lugar de `./wayprism`.

**Use uma instância descartável de um app de confiança.** O teste encerra
o processo que iniciou depois do primeiro callback, de uma falha ou do prazo
de 5 segundos. Ajuste com `--timeout 10`. Um display isolado continua dando
ao app acesso aos arquivos e à rede do usuário.

## WayPrism Doctor · conferir o ambiente

```sh
./wayprism doctor
./wayprism doctor --backend cage --require wl_seat
./wayprism doctor --backend weston --require wl_compositor:4 --json
```

O Doctor consulta o registro da sessão sem abrir uma janela ou solicitar
entrada. Exige `wl_compositor`, `wl_shm` e `xdg_wm_base`. Use `--require`
para acrescentar interfaces ou versões mínimas. Uma ausência opcional
aparece como `INFO`. A versão anunciada indica disponibilidade da interface.
O Doctor não testa os dispositivos em si.

## WayPrism CI · comparar o mesmo executável

```sh
./wayprism ci -- ./meu-app
./wayprism ci --json -- ./meu-app > resultado.json
```

O CI inicia dois displays privados, Cage e Weston, e executa o cliente uma
vez em cada um. Requer os compositores no PATH, com modo headless, Pixman
e kiosk shell no Weston. Para usar só um, passe `--backend cage` ou
`--backend weston`. O tamanho padrão do Weston é 1280 × 720.

Em um job Linux que já tenha os compositores, inclua o segundo comando
após o build e guarde o JSON mesmo se o teste falhar. Em `runs` cada
resultado tem `backend`, `ok` e `status`. Consulte `last_stage` e `trace`
para a sequência observada. O servidor fornece `protocol_error`. O
WayPrism interpreta a sequência em `finding` e sugere uma ação em `hint`.

- Saída 0 indica que todas as verificações solicitadas passaram.
- Saída 1 indica requisito ausente, falha do cliente ou teste inconclusivo.
- Saída 2 indica uso inválido ou erro de execução, como compositor ausente.

### Exemplo real · Calculadora do GNOME

```sh
export GDK_BACKEND=wayland GSK_RENDERER=cairo GTK_A11Y=none GSETTINGS_BACKEND=memory
./wayprism ci --weston-size 640x360 -- gnome-calculator
./wayprism ci --weston-size 640x720 -- gnome-calculator
```

No Fedora 45, com GNOME Calculator 51.1 e GTK 4.24.2, o primeiro comando
saiu com código 1. A janela ultrapassou a altura disponível em tela cheia.

```text
PASS  cage  complete  frame.done
FAIL  weston 640x360  protocol_error  commit.buffer
  xdg_wm_base#12 code=4 invalid_surface_state
  geometry_exceeds_fullscreen
  Window geometry 640x616 exceeds the fullscreen limit 640x360. Check minimum size.
```

Com 720 de altura o mesmo executável chegou a `frame.done` nos dois.
Tema, fontes e versões podem mudar a altura mínima.

## Alcance do piloto

Uma conexão, um cliente que respeita `WAYLAND_SOCKET`, primeira janela
XDG com buffer SHM. O proxy retransmite mensagens e descritores de arquivo.
O compositor vê as credenciais do proxy. Os tempos podem mudar.
O relatório omite o título da janela, conteúdo do buffer e saída do app.

O sucesso exige o ACK e o callback do primeiro commit com buffer.
`frame.done` confirma o callback enviado pelo servidor. Não verifica pixels,
exibição física nem encerramento normal. Apps sem callback, com buffers de
GPU ou que delegam a outra instância ficam fora deste teste.

## Regressão

`python3 -I tests/test_wayprism.py` testa os três comandos e compila um
cliente C independente. Só os testes precisam de compilador C, pkg-config,
wayland-scanner, wayland-protocols e headers de wayland-client.

Validação local com Python 3.15.3, Cage 0.3.1, Weston 15.0.2 e libwayland
1.26.0. Derivado do diagnóstico do [Blood Wayland 0.1.8](https://github.com/Levi1Queda/blood-wayland/tree/v0.1.8), sob [licença MIT](LICENSE).

## Aplicativos de produção

[Resultados de 123 execuções com nove programas](docs/APPS.md), incluindo
Writer, FFplay, Thunar, GTK e Qt. Para repetir um caso com Cage e Weston
a partir de um perfil temporário, use `python3 -I tests/apps.py --app qt5ct --limits`.
