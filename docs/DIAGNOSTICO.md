# Minha janela não apareceu. Onde começo?

[Início](../README.pt-BR.md) · [Comandos](CLI.md) · [JSON](CI.md)

Comece pelo `status`. Em seguida, procure `last_stage` e leia os eventos
anteriores em `trace`. A última etapa indica até onde o teste enxergou.
A causa pode estar várias mensagens antes dela.

## Geometria em tela cheia

Teste a mesma aplicação duas vezes. Neste exemplo, o Cage mantém o tamanho
e o Weston muda só de altura. Rode os comandos separadamente, pois o
primeiro pode retornar 1.

```sh
export GDK_BACKEND=wayland GSK_RENDERER=cairo GTK_A11Y=none GSETTINGS_BACKEND=memory
./wayprism ci --weston-size 640x360 -- gnome-calculator
./wayprism ci --weston-size 640x720 -- gnome-calculator
```

No teste local, o Weston a 640 × 360 terminou em `commit.buffer`.
O [registro](evidence/apps.jsonl) da Calculadora mostra o seguinte.

1. `configure` informou tela cheia a 640 × 360. O cliente respondeu
   com `ack_configure` para o mesmo serial.
2. `set_min_size` informou altura de 616. A última chamada
   `set_window_geometry` antes do commit enviou 640 × 616.
3. O servidor respondeu com `xdg_wm_base`, código 4, `invalid_surface_state`.
   Esse erro admite várias causas. A geometria excedente explica
   `geometry_exceeds_fullscreen` neste caso.
4. A 640 × 720, ambos chegaram a `frame.done`.

Para um quiosque, repita na menor resolução de produção. Verifique a
altura mínima do layout e o tratamento de tela cheia do toolkit.
Compare dimensões lógicas. O tamanho do buffer pode variar com escala
e decoração. O [qt6ct e o FFplay](APPS.md) mostram por que importa
examinar a geometria efetiva no commit.

## O mesmo último passo, outra causa

O teste `test_missing_ack` também termina em `commit.buffer`. A sequência
contém `configure` sem `ack_configure` antes do primeiro commit com buffer.
O Weston responde com `xdg_surface`, código 3, `unconfigured_buffer`.
Nesse caso, revise a ordem das mensagens do cliente. Confirme o serial
recebido antes do commit correspondente.

```sh
python3 -I tests/test_wayprism.py Integration.test_missing_ack
```

O teste passa quando reproduz o defeito esperado. Para outros achados,
`unknown_configure_serial` indica um ACK cujo serial não foi observado para
o papel atual. Em `commit_before_configure`, confira se o cliente fez o
commit inicial sem buffer e aguardou a configuração.

## Sem erro de protocolo

- **Sem etapas ou só `registry`.** Confira se o executável abre a própria
  janela, se o toolkit escolheu Wayland e se o app exige outras interfaces.
  Para o foot, compare `./wayprism doctor --backend weston --require wl_seat`
  com `./wayprism doctor --backend cage --require wl_seat`. A ausência é uma
  pista. Confirme em uma execução direta do app em ambiente descartável.
- **`timeout`.** O prazo terminou. Aumente `--timeout` para separar início
  lento de espera persistente. Com `no_frame_request`, o cliente não pediu
  callback para o commit. Isso é permitido. Se aparecer `unsupported_buffer`,
  teste o renderizador por software e confirme que ele usa SHM.
- **`client_closed`, `window_closed` ou `disconnect`.** O proxy observou
  fechamento do lado cliente, liberação da janela ou perda do transporte.
  Sem uma resposta explícita, a causa ainda está em aberto.
- **`client_error` ou `crash`.** Confira `app_exit`. Um código negativo
  indica término por sinal. Verifique o perfil de primeira execução e as
  dependências do app. O WayPrism descarta a saída do processo por padrão.
- **`invalid_sequence`.** Houve callback, mas o teste registrou um
  `finding`. Confira a sequência antes de concluir que o app está correto.
- **`runner_error`.** Leia `message`. Confira o executável, o socket da
  sessão e os componentes do compositor. Uma falha ao iniciar o teste
  não permite avaliar o cliente.

## Ao relatar um problema

Inclua versões, comando mínimo sem argumentos privados, ambiente, resolução,
resultado esperado e observado. Repita sem o proxy e informe se o sintoma
persistiu. Revise o JSON antes de compartilhar. Evite anexar logs brutos
que contenham dados de outras aplicações.
