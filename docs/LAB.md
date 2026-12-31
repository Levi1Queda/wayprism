# Como investigar uma diferença entre dois testes

[Início](../README.pt-BR.md) · [Replay](REPLAY.md) · [English](en/LAB.md)

## Quanto espaço falta?

```sh
caso=tests/fixtures/qt5ct-625.json
./wayprism fit "$caso"
./wayprism fit "$caso" --verify --json > ajuste.json
./wayprism report --from ajuste.json
```

O primeiro comando funciona offline. A tela de 800 × 625 precisa de mais
uma unidade de altura para a janela de 800 × 626. O Fit usa a última
geometria lógica explícita do papel XDG final e o configure confirmado.
Conserva a folga em cada eixo. O tamanho do buffer SHM pode incluir escala
e decorações e fica fora do cálculo.

Use uma gravação compatível com [Replay](REPLAY.md) ou um JSON de CI com uma
única execução do Weston. O caso precisa ter uma rejeição de geometria em
tela cheia com `xdg_wm_base` código 4 e tamanho configurado igual ao da saída.
O Fit aceita `-` para ler da entrada padrão. O limite é 1 MiB.

Com `--verify`, o WayPrism inicia dois displays privados do Weston. Para
confirmar o ajuste, a primeira reprodução precisa repetir a rejeição e a
segunda receber o callback com a configuração esperada e os mesmos pedidos
do cliente sintético. Isso testa a gravação. O aplicativo real pode escolher
outra geometria ao receber a nova configuração.

- **Saída 0** indica cálculo concluído ou, com `--verify`, ajuste confirmado.
- **Saída 1** indica que o par de resultados esperado não foi confirmado.
- **Saída 2** indica erro de entrada ou execução, inclusive Weston ausente.

## Edite um cenário sem alterar a gravação

Abra o [editor offline](../tools/replay.html). Escolha qt5ct, Calculadora ou
Monitor do sistema. Também é possível abrir um JSON individual ou de CI com
uma janela do Weston em tela cheia, geometria explícita e ACK válido.
Confira **Eventos da gravação** para comparar o configure com a geometria.
A hachura amplia excessos pequenos. Os números indicam as medidas do cenário.

Ajuste largura e altura ou clique em **Ajustar para 800 × 626** no exemplo
inicial. Para verificar o par de tamanhos calculado a partir da gravação,
marque **Comparar o original com o ajuste automático**. Alterar as medidas
manualmente volta ao Replay individual. Baixe `case.json` na pasta do
WayPrism e execute o comando copiado nessa pasta. O arquivo mantém os campos
da execução original do Weston, inclusive campos extras. Revise antes de
compartilhar. O navegador só estima o encaixe.

## Diff

Com Weston disponível, rode os comandos abaixo na raiz.

```sh
caso=tests/fixtures/qt5ct-625.json
./wayprism replay "$caso" --json --expect-match > antes.json
./wayprism replay "$caso" --json --weston-size 800x626 > depois.json
./wayprism diff antes.json depois.json
```

A primeira diferença é o `configure` na etapa 5. A altura passou de
625 para 626. O status mudou de `protocol_error` para `complete`.
O Diff alinha etapas pela posição, normaliza IDs e seriais na ordem de
aparecimento e compara também resultado, geometria de saída, SHM e amostras
do laboratório. Se uma etapa foi inserida, a comparação para na primeira
divergência da sequência. Use `--source weston` para selecionar uma execução
em cada JSON de CI e `--json` para automação. O comando funciona offline.

A saída 0 indica equivalência nesses campos. A saída 1 indica uma diferença,
inclusive uma melhora. A saída 2 indica entrada inválida ou ambígua.

## Reduza uma falha

```sh
./wayprism minimize tests/fixtures/qt5ct-625.json -o minimo.json
./wayprism replay minimo.json --expect-match
```

O redutor confirma o caso original, tenta retirar um pedido de tamanho mínimo
ou geometria por vez em ordem inversa e testa o resultado final novamente.
Mantém a remoção quando o diagnóstico, a interface e o código de erro se
repetem. No exemplo, `set_min_size` sai e `set_window_geometry` fica.

O piloto aceita apenas rejeições compatíveis com Replay de até 64 etapas.
Usa o compositor gravado em ambiente privado. Não há garantia de mínimo
global. O arquivo novo contém o resultado sintético verificado. A saída 1
indica que a rejeição não se repetiu e a saída 2 indica erro de execução,
entrada incompatível ou arquivo de destino existente.

## Troca de monitor e escala

```sh
./wayprism lab --sandbox --json -- /usr/bin/foot -c /dev/null -S -H /usr/bin/true > lab.json
./wayprism report --from lab.json
```

O Lab usa Sway e swaymsg num display privado, com duas saídas virtuais.
A primeira tem 1280 × 720 a 100%. A segunda tem 1600 × 900 a 125%.
Depois de observar a entrada e um callback para o buffer na primeira,
o WayPrism desativa apenas HEADLESS-1 pelo socket IPC do Sway temporário.
Ele exige uma nova anexação SHM com callback e entrada na segunda saída.

O app deve usar `wl_output.name`, escala fracionária e destino de viewport.
O teste compara pixels do buffer com as dimensões lógicas multiplicadas
pela escala preferida, com tolerância de um pixel por eixo. A escala em
`samples` usa unidades de 1/120. `unconfirmed_frames` conta callbacks sem
tamanho confirmado nessa escala. Um timeout pode significar que o toolkit
não usa esses protocolos ou que não houve redesenho. O Lab não confirma
o conteúdo visual, a suspensão da máquina ou o funcionamento de uma GPU.
Ele encerra o app ao final. A opção [--sandbox](CI.md) é recomendada.

[Nove execuções locais](evidence/lab.jsonl) com Sway 1.12 no Fedora 45,
três por app. O foot passou de 1280 × 720 para 1600 × 900. A Calculadora
do GNOME passou de 1320 × 760 para 1650 × 950. O qt6ct também confirmou
a segunda escala nas três tentativas. Essas amostras servem para Diff
e Report. O Replay continua limitado ao primeiro commit de uma janela.
