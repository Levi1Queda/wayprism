# Como o WayPrism observa a primeira janela

[Início](../README.pt-BR.md) · [Comandos](CLI.md) · [Código](../wayprism)

## Caminho das mensagens

```text
cliente lançado pelo teste
  ↕ WAYLAND_SOCKET (socket Unix herdado)
WayPrism · retransmissão e observação
  ↕ socket Unix do display
sessão selecionada, Cage, Weston ou Sway
```

1. `display` seleciona uma sessão ou inicia um compositor privado.
   O ambiente privado remove referências à tela anterior e ao barramento
   de sessão. Cada compositor recebe um diretório de execução temporário.
2. `observe` conecta o proxy ao servidor e passa ao cliente uma extremidade
   de um par de sockets. O cliente deve respeitar `WAYLAND_SOCKET`.
3. `relay` observa as duas direções. `Stream` recompõe mensagens que chegam
   fragmentadas ou agrupadas. `forward` passa os descritores de arquivo uma
   única vez e fecha as cópias locais. O proxy não mapeia os pixels.
4. `FirstWindow` associa a primeira janela XDG à sua `wl_surface`. Mantém
   o histórico de configuração, o último buffer pendente, a geometria e os
   IDs de callback. O resultado usa o callback associado ao primeiro commit
   com buffer. Uma resposta de sincronização não basta.
5. O executor interrompe a observação no desfecho ou prazo. Ele aguarda
   brevemente uma saída espontânea do cliente e encerra o processo direto
   se necessário. O compositor privado e seu diretório são liberados.

O Doctor usa outro caminho. `read_registry` solicita o registro e uma
sincronização. Processa anúncios e remoções até a resposta. `doctor`
compara as versões disponíveis com os requisitos. Nenhum cliente de
teste é lançado nesse modo.

## O que pode alterar o resultado

- O compositor vê as credenciais do proxy. A retransmissão pode alterar
  tempos. Confirme falhas sem o proxy antes de atribuí-las ao toolkit.
- O escopo cobre uma conexão e a primeira superfície de janela. Se o
  cliente recriar o papel XDG na mesma superfície antes do primeiro buffer,
  o teste exige nova configuração e novo ACK. Outra superfície não assume
  o lugar da primeira.
- Renderização via DMA-BUF, múltiplas conexões, processos que delegam a
  abertura e apresentação física ficam fora do piloto. Um callback sozinho
  não prova que o conteúdo é o esperado.
- A coleta aceita até 256 etapas. Uma sequência que ultrapasse o limite
  gera erro de execução. O relatório não é uma captura completa do tráfego.

## Privacidade e isolamento

O JSON registra etapas, identificadores, tamanhos, versões de interfaces
e resultados. Não inclui o título da janela, os pixels ou o texto livre do
erro de protocolo. Sem `--sandbox`, o aplicativo herda o ambiente do usuário com os ajustes
de display. Pode modificar arquivos e iniciar processos auxiliares. O teste
controla o filho direto, sem garantir o encerramento de toda a árvore.

Com [`--sandbox`](CI.md), um supervisor executado pelo Bubblewrap informa
se o cliente iniciou e qual foi seu código de saída. A comunicação Wayland
usa o descritor herdado. O proxy e o compositor ficam fora do isolamento.

Use um perfil separado para dados pessoais. Para testar artefatos de origem
desconhecida, use um ambiente isolado apropriado. Não trate o display privado
como uma barreira de segurança.

## Verificar mudanças

Na raiz, use Linux com Cage e Weston, compilador C, pkg-config,
wayland-scanner, headers de wayland-client e os XMLs de wayland-protocols.

```sh
python3 -I tests/test_wayprism.py
```

A [suíte](../tests/test_wayprism.py) compila o [cliente C](../tests/client.c)
em diretório temporário. Ela cobre o registro, mensagens fragmentadas,
geometria, recriação da janela, ACK ausente, sinais, prazo e resultados
parciais. Use [a bateria opcional](APPS.md) para validar aplicativos
instalados.

Ao mudar o protocolo observado, acrescente um controle válido e uma falha
isolada. Verifique os IDs, a última etapa e o código do servidor quando ele
existir. Atualize o [contrato JSON](CI.md) se a saída mudar.
