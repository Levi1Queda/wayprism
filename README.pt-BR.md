![WayPrism](assets/wayprism.png)

[English](README.md) · **Português** · 0.1.0-beta.6

Descubra onde um aplicativo Wayland parou de abrir a primeira janela.
O WayPrism acompanha as mensagens entre um processo novo e o compositor.
Funciona com executáveis já compilados, sem instalar Blood ou modificar o app.

**Piloto para Linux · XDG e memória compartilhada (SHM) · Python 3.9+**

## Explore o WayPrism inteiro

- [Doctor e Run](docs/CLI.md) mostram as interfaces disponíveis e os eventos até o primeiro callback.
- [CI](docs/CI.md) compara Cage, Weston e Sway com perfis temporários e isolamento opcional via Bubblewrap.
- [Record e Replay](docs/REPLAY.md) gravam e reproduzem o primeiro commit sem precisar do app original no destino.
- [Fit, Diff e Minimize](docs/LAB.md) calculam o espaço que falta, identificam a primeira diferença e reduzem a falha.
- [Lab](docs/LAB.md) testa a troca de monitor de 100% para 125% em um Sway privado.
- [Report](docs/CI.md) transforma os resultados em Markdown para revisão e compartilhamento.

[Baixe a apresentação interativa](https://github.com/Levi1Queda/wayprism/raw/refs/heads/main/WayPrism.html)
ou abra o arquivo [WayPrism.html](WayPrism.html) do projeto no navegador.
Explore os dez comandos, filtre 156 execuções gravadas de nove aplicativos
e abra os casos compatíveis no editor de Replay. Tudo funciona offline.

![O WayPrism compara Cage, Weston e Sway e mostra a troca de escala de 100% para 125%](assets/panorama.png)

Para gerar uma cópia em `WayPrism-local.html`, rode na raiz do projeto.

```sh
python3 -I tools/panorama.py
```

## Primeiro teste

Com Cage e foot disponíveis, rode na raiz do projeto.

```sh
./wayprism doctor --headless --require wl_seat
./wayprism --headless -- foot -c /dev/null -S -H /usr/bin/true
```

Procure `PASS  cage  ready` no primeiro comando e `frame.done` no segundo.
O primeiro confere interfaces. O segundo confirma que o compositor enviou
o callback solicitado para o primeiro commit com buffer. A tela é virtual.
O teste não lê os pixels nem comprova apresentação em um monitor.

**Use uma instância descartável de um app de confiança.** O WayPrism encerra
o processo iniciado após o teste. O display privado não isola arquivos,
rede ou configurações do usuário.

Para usar em outro projeto, copie [wayprism](wayprism). Se o arquivo perdeu
a permissão de execução, use `python3 -I wayprism` no lugar de `./wayprism`.
O script usa só a biblioteca padrão. Ao redistribuir, inclua também
[LICENSE](LICENSE) e [NOTICE](NOTICE).

## Instalação opcional

Rode `./install.sh` na raiz. Por padrão, o programa vai para
`~/.local/bin/wayprism` e os avisos para `~/.local/share/doc/wayprism/`.
Não precisa de sudo. Para usar outro destino, passe um caminho absoluto
em `PREFIX`. O instalador recusa sobrescrever arquivos existentes.
Confira a versão com `~/.local/bin/wayprism --version`.

## Três compositores com isolamento do cliente

```sh
./wayprism doctor --backend sway
./wayprism ci --backend all --sandbox -- ./meu-app
```

O modo `all` acrescenta o Sway à dupla padrão Cage e Weston. Sway e Cage
usam wlroots. O Sway inicia sem carregar a configuração do seu desktop.

Com `--sandbox`, o Bubblewrap oculta a pasta pessoal e o projeto, limpa o
ambiente e separa a rede do cliente. Se o isolamento falhar, a execução
termina com código 2. O proxy e o compositor continuam no host.
[Limites e requisitos](docs/CI.md) · [Resultado real](docs/evidence/qt5ct-sandbox.md)

## Replay sem o aplicativo original

```sh
./wayprism replay tests/fixtures/qt5ct-625.json --expect-match
./wayprism replay tests/fixtures/qt5ct-625.json --weston-size 800x626
```

O Weston rejeita a janela e aceita o mesmo pedido com um pixel a mais
de altura disponível. O Replay reconstrói o primeiro commit XDG/SHM com
pixels zerados. [Grave seu caso](docs/REPLAY.md) ou [compare os três
compositores](docs/evidence/replay-qt5ct.md).

## Compare, reduza e teste a troca de monitor

- `./wayprism fit tests/fixtures/qt5ct-625.json` calcula quanto falta sem iniciar o Weston.
  Acrescente `--verify` para comparar as duas resoluções em displays privados.
- Abra o [editor offline](tools/replay.html) para ajustar largura e altura, ver os
  eventos e explorar três casos reais ou seu JSON de CI.
- `./wayprism diff antes.json depois.json` mostra a primeira diferença.
- `./wayprism minimize caso.json -o minimo.json` testa pedidos de tamanho dispensáveis.
- `./wayprism lab --sandbox -- ./meu-app` testa a mudança de 100% para 125% no Sway.

[Exemplos e limites](docs/LAB.md) · [Resultados](docs/evidence/lab.jsonl)

## WayPrism Report

```sh
./wayprism report --app "qt5ct 1.9" --weston-size 800x625 -- qt5ct
./wayprism report --from resultado.json -o relato.md
```

O primeiro comando testa o app no Cage e no Weston. O segundo transforma
um JSON já salvo em Markdown sem executar o app. Veja o [relato real](docs/evidence/qt5ct-report.md).
CI e Report ao vivo usam um perfil temporário por compositor. Sem `--sandbox`, o processo
mantém as permissões do usuário e o acesso à rede. [Detalhes](docs/CI.md).

## Escolha a verificação

- [WayPrism e Doctor](docs/CLI.md) — testar um aplicativo ou conferir as
  interfaces do ambiente, inclusive sem abrir janela.
- [WayPrism CI](docs/CI.md) — comparar Cage, Weston e Sway, preservar o JSON e
  devolver o código de saída correto ao pipeline.
- [Interpretar o diagnóstico](docs/DIAGNOSTICO.md) — identificar a última
  etapa, distinguir um erro do servidor de uma hipótese e escolher o próximo teste.
- [Como funciona](docs/ARQUITETURA.md) — conexão, privacidade, limitações e regressões.
- [Nove aplicativos reais](docs/APPS.md) — 123 execuções locais, incluindo
  Writer, FFplay, Thunar e as diferenças entre qt5ct e qt6ct.

## Por que a Calculadora do GNOME não abriu?

No Fedora 45, a Calculadora 51.1 com GTK 4.24.2 precisava de 616 unidades
de altura. O Weston em modo quiosque ofereceu 360. A aplicação confirmou
a configuração e enviou uma geometria maior que o limite de tela cheia.

```text
PASS  cage  complete  frame.done
FAIL  weston 640x360  protocol_error  commit.buffer
  xdg_wm_base#12 code=4 invalid_surface_state
  geometry_exceeds_fullscreen
  Window geometry 640x616 exceeds the fullscreen limit 640x360. Check minimum size.
```

Ao mudar só a altura do Weston para 720, o mesmo binário recebeu o callback
nos dois ambientes. [Reproduza a comparação](docs/DIAGNOSTICO.md#geometria-em-tela-cheia).
Os tamanhos podem variar com versão, tema e fontes.

## Um pixel de diferença

![Demo do qt5ct com o Weston a 800 × 625 e 800 × 626](assets/first-window.gif)

[Como contribuir](CONTRIBUTING.md) · [Segurança](SECURITY.md) · [Notas da beta](CHANGELOG.md)

## Licença

[Apache License 2.0](LICENSE). Ao redistribuir, inclua os [avisos de atribuição](NOTICE).
