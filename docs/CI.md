# WayPrism CI

[Início](../README.pt-BR.md) · [Ambiente](CLI.md) · [Diagnóstico](DIAGNOSTICO.md)

## Integrar depois do build

No runner Linux, disponibilize Python, o cliente e os compositores do teste.
O comando abaixo inicia primeiro o Cage e depois o Weston em diretórios
privados separados. Ele tenta os dois mesmo quando o primeiro falha.

```sh
./wayprism ci -- ./meu-app
```

Para testar um só compositor, use `--backend cage` ou `--backend weston`.
O CI sempre cria displays privados. A opção `--headless` é de `run` e `doctor`.
Escolha o tamanho do Weston com `--weston-size 800x480`. O Cage mantém sua
própria resolução. Para isolar o efeito do tamanho, compare duas execuções
do Weston mantendo as outras condições.

**Controle o estado do app.** O CI reutiliza os arquivos de configuração do
usuário entre os dois processos. Se o primeiro uso cria um perfil, prepare
perfis equivalentes antes de cada execução. Veja o exemplo do Writer em
[tests/apps.py](../tests/apps.py).

## Preservar evidência mesmo na falha

Este exemplo completo usa Bash e o terminal foot. Substitua o trecho após
`--` pelo comando do seu app. Salve `resultado.json` como artefato mesmo
quando o job falhar. O script imprime uma linha por ambiente.

```bash
set -eu
rc=0
./wayprism ci --json -- foot -c /dev/null -S -H /usr/bin/true > resultado.json || rc=$?
if test -s resultado.json; then
  python3 -I - <<'PY'
import json
with open("resultado.json") as file:
    report = json.load(file)
if report["format"] != 1:
    raise SystemExit("Formato desconhecido")
for run in report["runs"]:
    print(run["backend"], run["status"], run.get("last_stage"),
          run.get("hint") or run.get("message", ""))
PY
else
  echo "Sem relatório. Confira o comando e stderr." >&2
  exit 2
fi
exit "$rc"
```

No Weston sem assento, o foot termina com 230. Nesse cenário o comando
acima retorna 1 e mantém a linha de sucesso do Cage. Para confirmar o
requisito, execute `./wayprism doctor --backend weston --require wl_seat`.

## Códigos de saída

- **0** — todos os ambientes selecionados passaram.
- **1** — requisito ausente, teste inconclusivo ou falha observada.
- **2** — parâmetros inválidos ou erro do executor. Um compositor ausente
  também gera 2, mesmo se o outro passar. Erros de sintaxe podem produzir
  apenas ajuda em stderr.
- Interrupções podem encerrar o processo antes da emissão do JSON.

## Contrato JSON · formato 1

Todos os relatórios têm `format` e `ok`. Em CI, `runs` contém um relatório
por compositor, inclusive com `--backend`. Para `run` e `doctor`, leia
o objeto diretamente na raiz. Os exemplos gravados estão em
[evidence](evidence/).

- `backend` identifica `session`, `cage` ou `weston`. `output` contém a
  resolução solicitada ao Weston. `status` resume o desfecho.
- **Doctor.** `checks[]` contém `interface`, `required`, `minimum`,
  `advertised` (nulo quando ausente), `status` (`ok`, `missing` ou `too_old`)
  e, se necessário, `impact`. O resultado é `ready` ou `requirements_failed`.
- **Cliente.** `trace[]` tem etapas em ordem de observação. `last_stage`
  pode ser nulo. `shm` descreve o buffer em pixels. `globals` é uma seleção
  do que passou pela conexão do cliente. Para consultar requisitos use o Doctor.
- **Falha.** `protocol_error` registra `interface`, `id`, `code` e às vezes
  `name`. A interface pode ser desconhecida. `finding` classifica a sequência
  observada. `hint` sugere uma verificação. `message` pode explicar falhas
  do executor. Esses campos são opcionais.
- `app_exit` aparece quando o cliente termina por conta própria durante a
  observação ou a breve espera final. O código pertence ao app e pode ser
  negativo em caso de sinal. Use o código do WayPrism para decidir o job.

Trate campos extras como extensões. Evite depender de IDs ou seriais fixos.
Um erro antes da conexão pode omitir toda a sequência. O utilitário opcional
[tests/apps.py](../tests/apps.py) emite JSONL, um objeto por linha, com
`app` e `attempt` adicionais.
