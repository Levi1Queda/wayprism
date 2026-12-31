# WayPrism Replay

[Início](../README.pt-BR.md) · [English](en/REPLAY.md) · [Relato real](evidence/replay-qt5ct.md)

Você recebeu uma falha que só acontece em uma resolução. O Replay usa o
JSON da primeira janela para abrir uma superfície de teste em um compositor
privado. Ele envia pedidos reais, aguarda as respostas e compara o resultado
com o original. A máquina de destino precisa do WayPrism e do compositor
escolhido. O aplicativo original só é necessário para gravar.

## Experimente sem o qt5ct

Na raiz do pacote, com Weston headless, Pixman e kiosk shell disponíveis,
rode os dois comandos.

```sh
./wayprism replay tests/fixtures/qt5ct-625.json --expect-match
./wayprism replay tests/fixtures/qt5ct-625.json --weston-size 800x626
```

A [gravação](../tests/fixtures/qt5ct-625.json) veio do qt5ct 1.9 no Fedora 45.
O primeiro teste usa a tela original de 800 × 625. O cliente confirma o
configure, pede geometria 800 × 626 e o Weston rejeita o commit com
`xdg_wm_base` código 4. **FAIL + MATCH** significa que o erro se repetiu.
O segundo teste dá mais um pixel de altura. **PASS + CHANGED** significa
que o servidor enviou o callback e o resultado mudou. Ambos devolvem 0
nesse exemplo por causa do `--expect-match` no primeiro comando.

## Grave um caso

```sh
./wayprism record --backend weston --weston-size 800x625 --sandbox -o caso.json -- qt5ct
```

Use um app descartável. O comando inicia o app e o encerra ao final.
O padrão é Cage com perfil temporário. A opção [--sandbox](CI.md) exige
Bubblewrap. Escolha um nome novo para o arquivo. A gravação de um erro
suportado salva o JSON e retorna 1. Uma janela válida retorna 0.
Falha de preparação, gravação incompleta ou arquivo existente retorna 2.
Para diagnósticos fora da cobertura do Replay, salve a saída de `run --json`.

## Compartilhe e compare

Revise o arquivo antes de enviar. O Replay recebe uma gravação ou um
resultado compatível de `run --json` ou `ci --json`. Em um arquivo com
vários resultados, `--source` seleciona a linha de origem e `--backend`
escolhe onde repetir. Para ler da entrada padrão, use `-` em vez do caminho.

```sh
./wayprism replay caso.json --backend all --json > comparacao.json
./wayprism report --from comparacao.json -o relato.md
./wayprism replay resultado-ci.json --source weston --backend sway
```

O primeiro comando pode sair com 1 e ainda produzir JSON válido.
O destino padrão é o compositor gravado. O valor `session` usa Cage.
`--backend all` testa Cage, Weston e Sway. Só o Weston aceita alterar o
tamanho. Os demais usam seus próprios ambientes. O prazo padrão é de cinco
segundos por reprodução, ajustável por `--timeout`.

- `ok` indica se a primeira janela completou o teste. Por padrão, uma falha
  observada retorna 1.
- `matched` compara o estado, o diagnóstico e, quando presente, a interface
  e o código de erro. `--expect-match` retorna 0 se todos coincidirem ou 1
  se algum mudar. IDs e seriais podem variar. Os detalhes de cada confronto
  ficam em `runs[].replay`.
- Entrada inválida, arquivo incompatível ou erro do executor retorna 2.
  Um timeout ou uma desconexão não comprovam a reprodução de erro de protocolo.

## O que a gravação preserva

O Replay recria o último papel XDG da primeira superfície, o commit vazio,
uma configuração, a presença ou ausência de ACK, tamanhos mínimos, dimensões
lógicas, pedidos de callback e a última anexação antes do commit com buffer.
O serial vem do novo servidor. O buffer XRGB8888 tem o tamanho gravado e
pixels zerados. Não há vídeo, título, teclado, comando, caminhos do app,
descritores ou conteúdo do buffer no arquivo gerado por `record`.

É uma reprodução reduzida do primeiro commit. Ela não confirma que o app
foi corrigido. Não reproduz tempos, deslocamentos, transformações, escala,
extensões, múltiplas configurações, interações, GPU, falhas anteriores à
janela nem encerramentos por sinal. O cliente sintético roda dentro do
WayPrism. Não interpreta comandos do arquivo. Use um ambiente descartável
ao avaliar arquivos de origem desconhecida.

## Cobertura local

`python3 -I tests/replay_survey.py` verifica os [123 registros](evidence/apps.jsonl)
e os [24 registros de isolamento](evidence/sandbox-apps.jsonl) com os três
compositores instalados. No Fedora 45, reproduzimos 113 callbacks e 24
rejeições de geometria. Dez execuções do foot acabaram no registro de
interfaces, antes de existir uma janela. O teste as contabilizou à parte.
O cliente C de regressão também cobre ACK ausente, código 3. A validação
local usou Weston 15.0.2, Cage 0.3.1 e Sway 1.12.
