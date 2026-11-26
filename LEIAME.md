# Projeto Final AOC2: ECU de bancada (hardware-in-the-loop) na Raspberry Pi Pico

A Pico funciona como a unidade de controle de um motor monocilíndrico 4 tempos:
- lê o pedal, abre a borboleta eletrônica (servo) e controla a marcha lenta
- calcula injeção e ignição por mapas em CSV e corrige a mistura pela sonda lambda
- corta a ignição no limitador (9.500 rpm) e a injeção na desaceleração
- detecta cabo solto no pedal e fecha a borboleta
- faz o "som" e acende um LED a cada centelha, e acende o LED do bico pelo tempo de injeção

O motor não existe: ele é um modelo físico simplificado (`motor.py`) rodando na própria Pico,
como num teste HIL. A ECU só enxerga o RPM e a sonda lambda, como enxergaria num motor real.
**A sonda lambda também é simulada.** O controle que corrige a mistura é real, mas o sinal vem do modelo.

## Arquivos
```
pico/                     -> todos vão para a Pico (Thonny: Salvar como > Raspberry Pi Pico)
  config.py               pinos e calibração (único arquivo a editar)
  main.py                 laço principal: Timer de 5 ms, tarefas em várias taxas
  ecu.py                  lógica da ECU (pedal, borboleta, lenta, mapas, lambda, limites)
  motor.py                MODELO SIMULADO do motor (não é parte da ECU)
  mapas.py                leitura dos CSV e interpolação bilinear
  hw.py                   hardware: pedal, servo, ignição (buzzer + LED), LED do bico, botão, LCD
  filtros.py, logger.py   média móvel, histerese; telemetria em CSV/serial
  mapa_inj.csv            mapa de injeção bem calibrado
  mapa_inj_pobre.csv      mapa com 25% menos combustível (mal calibrado)
  mapa_ign.csv            mapa de avanço de ignição
  teste_hardware.py       teste de cada módulo (rodar primeiro)
pc/
  gerar_mapas.py          "dinamômetro virtual": gera os 3 CSV a partir do modelo
  captura.py              grava a telemetria da serial em CSV
  graficos.py             gera as figuras e o resumo numérico do relatório
teste/                    simulador do hardware usado para testar no PC (não vai para a placa)
```
Biblioteca do guia que também precisa estar na Pico: `lcd1602.py`.
(O servo é controlado direto por PWM; não precisa do `servo.py` da Lição 13.)

## Ligações no Grove Shield
| Módulo | Porta | Papel |
|---|---|---|
| LCD 16x2 | I2C1 | painel |
| Potenciômetro rotativo | A0 | pedal do acelerador |
| Botão | A1 | toque curto: troca tela · toque longo (1 s): troca mapa |
| LED | D16 | centelha (vela) |
| LED | D18 | bico injetor |
| Servo | D20 | borboleta eletrônica |
| Buzzer | UART0 | som da ignição |

Se o buzzer não tocar no teste, troque `PINO_BUZZER = 1` por `0` no `config.py`.

## Passo a passo
**1. Montagem e teste (dia 1)**
1. Ligue tudo conforme a tabela.
2. Salve na Pico todos os arquivos de `pico/` (inclusive os 3 `.csv`) e o `lcd1602.py`.
3. Rode `teste_hardware.py`. O LCD escreve, cada LED pisca 3 vezes, o servo abre e fecha,
   o buzzer e o LED da centelha fazem 1.500 → 9.500 rpm e o LED do bico vai clareando.
4. Ainda no teste, gire o potenciômetro de ponta a ponta. O curso útil do pedal é de 10% a 90% do ADC
   (acima de 90% já é pedal no fundo). Abaixo de 3% a ECU entende como **cabo solto** e entra em falha.
   Isso é proposital, igual a pedal de carro. Se no início do curso o potenciômetro já fica abaixo de 3%,
   ajuste `PEDAL_FALHA_BAIXO`.
5. Se o servo abrir para o lado errado, troque `SERVO_ANG_FECHADA` e `SERVO_ANG_ABERTA`.

**2. Funcionamento**
Rode `main.py`. O motor "dá partida" sozinho e fica em marcha lenta (~1.500 rpm): 12 estalos por
segundo no buzzer e no LED da centelha.
- Pedal: gire o potenciômetro. O servo segue, o RPM sobe, o som acompanha e o LED do bico fica mais forte.
- Pedal todo: o motor bate no limitador (9.500 rpm) e o som e o LED da centelha cortam em pulsos.
- Soltar o pedal: corte de injeção (LED do bico apaga, som baixo) e volta para a lenta.
- Toque longo: troca o mapa. **BOM** → **POBRE** (motor engasga; dá para ouvir e ver os estalos faltando)
  → **POBRE+SONDA** (a correção sobe até ~+33% e o motor volta a ficar liso) → BOM.
- Toque curto: troca a tela do LCD (RPM/lambda · injeção/avanço · duty do bico/estado · falhas/desempenho).
- Gire o potenciômetro até o início do curso (abaixo de 3%): **falha do pedal**, a borboleta fecha e o LCD
  mostra FALHA PEDAL. Volte para o meio: depois de 1 s a ECU recupera.

**Sobre os LEDs no vídeo:** acima de ~50 Hz (≈ 6.000 rpm) o olho não vê mais as piscadas da centelha,
só o LED aceso. As piscadas e os estalos faltando aparecem bem em marcha lenta. A câmera também
pode criar efeito estroboscópico. O LED do bico em lenta fica quase apagado (~1% do ciclo); ele aparece
com carga.

**3. Coleta para o relatório (dia 2)**
Feche o Thonny, deixe o `main.py` rodando e rode `python pc/captura.py`
(precisa de `pip install pyserial matplotlib`). Siga o roteiro (~1,5 min):
| Tempo | Ação |
|---|---|
| 0:00 | Lenta por 10 s (modo BOM) |
| 0:10 | Pedal no fundo por 3 s, soltar, esperar voltar à lenta |
| 0:25 | Toque longo → POBRE. Lenta por 5 s |
| 0:30 | Pedal no fundo por 3 s, soltar, esperar a lenta |
| 0:45 | Toque longo → POBRE+SONDA. Pedal em ~40% por 5 s (correção convergindo) |
| 0:50 | Soltar, esperar a lenta, pedal no fundo por 3 s, soltar |
| 1:10 | Pedal em ~30%, girar até o início do curso (falha) por 2 s, voltar para 30%, soltar |

**Importante:** as puxadas devem começar **da marcha lenta**. O tempo de 3.000 a 9.000 rpm só é
comparável se o motor estiver abaixo de 3.000 rpm quando o pedal vai ao fundo.

Ctrl+C e depois `python pc/graficos.py sessao_...`. Isso gera `fig1`…`fig4` e o RESUMO com os
números. Copie para o relatório nos lugares marcados com 【PREENCHER】.

**4. Vídeo (dia 3)**: roteiro no apêndice do relatório.

## Ajustes finos
- Som e LED da centelha: `SOM_DUTY` (largura de cada pulso).
- `CILINDROS` muda o modelo, o som e o LED juntos (2 = bicilíndrico, 4 = quatro cilindros).
  Se mudar, refaça os mapas com `python pc/gerar_mapas.py` e reveja o limitador.
- Se o laço ficar lento (tela 4 do LCD mostra `Laco` alto e `Perd` subindo), aumente `LCD_PERIODO_MS`.

## Se algo der errado
- `ImportError: lcd1602`: falta salvar a biblioteca do guia na Pico.
- `OSError: [Errno 2]` ao iniciar: faltam os arquivos `.csv` na Pico.
- Motor morre ou oscila em lenta: aumente `LENTA_BASE` (ex.: 12).
