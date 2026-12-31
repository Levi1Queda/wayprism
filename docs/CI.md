# WayPrism CI

[Início](../README.pt-BR.md) · [Ambiente](CLI.md) · [Diagnóstico](DIAGNOSTICO.md)

## Integrar depois do build

No runner Linux, disponibilize Python, o cliente e os compositores do teste.
O comando abaixo inicia primeiro o Cage e depois o Weston em diretórios
privados separados. Ele tenta os dois mesmo quando o primeiro falha.

```sh
./wayprism ci -- ./meu-app
```

Para testar apenas um, use `--backend cage`, `--backend weston` ou
`--backend sway`. Use `--backend all` para os três. Um compositor
indisponível gera erro de execução e os outros continuam.
O CI sempre cria displays privados. A opção `--headless` é de `run` e `doctor`.
Escolha o tamanho do Weston com `--weston-size 800x480`. O Cage mantém sua
própria resolução. Para isolar o efeito do tamanho, compare duas execuções
do Weston mantendo as outras condições.

## O que fica isolado

O CI e o Report ao vivo criam um diretório por compositor. Cada processo
recebe seu próprio display, `XDG_RUNTIME_DIR`, `HOME`, diretórios XDG de
configuração, dados, estado e cache e pastas temporárias (`TMPDIR`, `TMP`,
`TEMP`). Esses diretórios são removidos ao final. Para reaproveitar
configurações, passe `--inherit-profile`. O display continua privado.
Sem `--sandbox`, o comando `run` mantém o perfil habitual, inclusive com `--headless`.

Isso evita que um app que respeite essas variáveis carregue preferências
criadas na execução anterior. Sem `--sandbox`, o diretório de trabalho, outras variáveis
de ambiente, arquivos acessíveis e rede continuam disponíveis. Caminhos
absolutos de perfil passados ao app podem ser reutilizados. Para código
não confiável use um executor descartável sem credenciais. O comando local
não inicia uma VM ou contêiner. A suíte do GitHub usa contêineres por
distribuição, com os três compositores no mesmo job.

## Isolamento opcional com Bubblewrap

```sh
./wayprism run --backend sway --sandbox -- /usr/bin/foot -c /dev/null -S -H /usr/bin/true
./wayprism ci --backend all --sandbox -- ./meu-app
./wayprism report --backend all --sandbox --weston-size 800x625 --app qt5ct -- qt5ct
```

Requer Linux com namespaces de usuário liberados, Bubblewrap no PATH
com suporte a `--disable-userns`, Python em `/usr/bin/python3` e os
compositores selecionados. Não use sudo. O modo exige display privado
e rejeita `--inherit-profile`. O Doctor consulta o compositor sem abrir
um cliente de teste, por isso não aceita `--sandbox`.

O cliente recebe rede e processos separados, ambiente mínimo, pasta de
trabalho vazia e diretórios temporários. O sistema em `/usr` fica acessível
para leitura, com `/usr/local` oculto. Fora desse caminho, só o executável
selecionado é montado em `/app/client`. Recursos ao lado do binário, scripts
passados como argumento, serviços da sessão e áudio real ficam indisponíveis.
Não passe credenciais em argumentos. O supervisor e o app usam o mesmo kernel
do host. O proxy e o compositor não são isolados. Para código desconhecido,
mantenha um executor descartável sem segredos.

Os campos `sandbox=active` e `sandbox=not_started` distinguem o início
confirmado de uma falha de preparação. Se a opção não foi usada, o campo
não aparece. O modo nunca tenta novamente fora do isolamento. O Report
preserva a opção no comando de reprodução. [Ver exemplo](evidence/qt5ct-sandbox.md).

## WayPrism Report

```sh
./wayprism report --from resultado.json -o relato.md
./wayprism report --from docs/evidence/weston-doctor.json
./wayprism report --app "qt5ct 1.9" --weston-size 800x625 -- qt5ct
```

Com `--from`, leia um documento JSON de formato 1 de até 1 MiB gerado
por run, doctor ou ci. Use `--from -` para stdin. Para JSONL, selecione
apenas uma linha. Nenhum app é executado. Converter com sucesso retorna
0 mesmo se o diagnóstico original falhou. Preserve o código do CI no job.
Sem `--from`, o Report executa o mesmo teste do CI e mantém seu código de
saída. O Markdown vai para stdout ou para um arquivo novo com `-o`.
Arquivo existente ou entrada inválida retorna 2.

O [relato em inglês](evidence/qt5ct-report.md) inclui etapas, tamanhos,
erros e comandos com o marcador `./my-app`. O Report usa campos selecionados.
Exclui o caminho e os argumentos do app, texto livre e nomes de interfaces
personalizadas do Doctor. O rótulo `--app` é público. Revise o arquivo e
complete as versões antes de compartilhar. Nada é enviado automaticamente.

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
./wayprism report --from resultado.json -o relato.md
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

- `backend` identifica `session`, `cage`, `sway` ou `weston`. `output` contém a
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

## Replay e Lab

O [Replay](REPLAY.md) adiciona `matched` e a comparação `replay` por execução.
O [Lab](LAB.md) inclui em `samples` o nome da saída virtual, a escala em
unidades de 1/120, o tamanho SHM, o viewport e o callback. O contador
`unconfirmed_frames` registra callbacks observados com escala anterior ou
tamanho não confirmado. O Diff compara também os nomes das saídas.

## Fit

O [Fit](LAB.md) usa `mode: "fit"`. O plano inclui `original`, `geometry`,
`suggested` e `increase` com `width` e `height`. No cálculo offline, `ok`
indica que o plano foi calculado e `verified` é nulo. Com `--verify`,
`runs` contém as reproduções original e ajustada, nessa ordem. Nesse modo
`ok` e `verified` indicam se o par esperado foi confirmado. Uma verificação
bem-sucedida tem `runs[0].ok` falso e `runs[1].ok` verdadeiro. O Report
aceita o JSON dos dois modos.
