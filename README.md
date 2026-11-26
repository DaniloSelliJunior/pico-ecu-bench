# pico-ecu-bench: ECU de bancada com motor simulado na Raspberry Pi Pico

Unidade de controle de motor (ECU) para um motor monocilíndrico 4 tempos, escrita em MicroPython
para a Raspberry Pi Pico (RP2040). O motor é simulado na própria placa e a ECU o controla com
hardware real: pedal, borboleta eletrônica, pulsos de ignição e de injeção. É uma versão
simplificada de um ensaio *hardware-in-the-loop* (HIL): a ECU e os atuadores são reais, mas o
modelo do motor roda no mesmo processador e os sensores dele chegam como variáveis, não como
sinais elétricos.

> Projeto final da disciplina Arquitetura e Organização de Computadores 2 (DC-UFSCar, 2026).

![Aceleração com borboleta toda aberta: mapa bom, mapa pobre e mapa pobre com correção lambda](docs/img/fig2_puxadas.png)

*Puxadas com o pedal no fundo (execução simulada). Com o mapa de injeção 25% pobre, o motor
falha e não passa de 6.000 rpm. Com a correção lambda em malha fechada, a ECU compensa +33% e
o motor volta a acelerar como com o mapa bem calibrado.*

## O que a ECU faz

- **Pedal eletrônico (APPS)**: média móvel, zona morta e diagnóstico de cabo solto. O curso útil
  fica no meio da faixa elétrica (10% a 90%), como num pedal real.
- **Borboleta eletrônica (drive-by-wire)**: servo segue o pedal com limite de velocidade
  (400 %/s).
- **Marcha lenta**: controle PI no RPM atuando na borboleta, com anti-windup.
- **Injeção e ignição por mapas**: tabelas RPM × borboleta (estratégia *alpha-N*) em CSV,
  com interpolação bilinear. Trocar a calibração é trocar o arquivo.
- **Correção lambda em malha fechada**: controle integral pela sonda, limitado a ±40%,
  suspenso durante cortes e com espera para a sonda se recuperar.
- **Limitador de giro** (9.500 rpm, corte de ignição com histerese) e **corte de injeção em
  desaceleração** (DFCO).
- **Pulsos de ignição e injeção em hardware**: o PWM gera um estalo no buzzer e uma piscada num
  LED a cada centelha, e acende um segundo LED pelo tempo de cada injeção. Falhas de combustão
  e o corte do limitador aparecem como pulsos faltando.
- **Telemetria**: CSV a 10 Hz pela serial USB e a 2 Hz na flash, com scripts para capturar
  e gerar gráficos no PC.

## O que é real e o que é simulado

| Real (hardware e software da ECU) | Simulado (`motor.py`) |
|---|---|
| Leitura do pedal, diagnóstico de cabo solto | Rotação, enchimento de ar, torque e atrito |
| Borboleta (servo) e controle de marcha lenta | Mistura real e falhas de combustão |
| Mapas, interpolação, correção lambda, limitador, DFCO | Sinais dos sensores: RPM e sonda lambda |
| Pulsos de ignição e injeção por PWM (buzzer e LEDs) | |
| Painel LCD, botão, telemetria | |

A ECU só enxerga do modelo o que enxergaria num motor real: o RPM e a sonda lambda. Os
coeficientes do modelo foram escolhidos para dar um comportamento plausível; não representam
um motor real específico.

## Arquitetura

```mermaid
flowchart LR
    subgraph IN[Entradas reais]
        P[Potenciômetro<br/>pedal]
        B[Botão<br/>tela e mapa]
    end
    subgraph ECU[ECU · Raspberry Pi Pico]
        E1[Pedal: filtro e diagnóstico]
        E2[Borboleta: slew e lenta PI]
        E3[Mapas + correção lambda]
        E4[Limitador e corte de injeção]
    end
    M[Motor simulado<br/>mono 4 tempos<br/>motor.py]
    subgraph OUT[Atuadores reais]
        S[Servo<br/>borboleta]
        Z[Buzzer + LED<br/>centelha]
        J[LED<br/>bico injetor]
        L[LCD 16x2]
    end
    P --> ECU
    B --> ECU
    ECU -- borboleta, injeção, avanço, corte --> M
    M -- RPM e lambda --> ECU
    ECU --> S & Z & J & L
```

Um `machine.Timer` dispara a cada 5 ms e a interrupção só incrementa um contador. Todo o
trabalho roda no laço principal (ISR curta + processamento adiado), em várias taxas derivadas
do mesmo tick:

| Tarefa | Taxa |
|---|---|
| Modelo do motor + som e LED da centelha | 200 Hz |
| ECU (pedal, borboleta, lenta, mapas, lambda, limites) + LED do bico | 100 Hz |
| Servo | 50 Hz |
| Telemetria pela serial | 10 Hz |
| LCD | 4 Hz |

O modelo avança com passo fixo de 5 ms. Se o laço atrasa (escrita no LCD, por exemplo), os
ticks pendentes são processados em sequência e a simulação continua correta.

### Uso dos periféricos do RP2040

O RP2040 tem 8 fatias de PWM, cada uma com dois canais que compartilham a frequência
(o pino GPn está na fatia (n/2) mod 8). Isso definiu a ligação:

- o servo (GP20) prende a fatia 2 em 100 Hz;
- o buzzer (GP1) e o LED da centelha (GP16) ficam juntos na fatia 0, de propósito: mesma
  frequência, então o LED pisca junto com o som;
- o LED do bico (GP18) tem a fatia 1 só para ele, com duty = tempo de injeção ÷ período do ciclo.

Num mono 4 tempos há uma centelha e uma injeção a cada 2 voltas: f = RPM/120, de 12,5 Hz na
lenta a 79 Hz no limitador. A CPU só ajusta frequência e duty; quem gera cada pulso é o
periférico.

## Hardware

Kit Grove Starter Kit para Raspberry Pi Pico + Grove Shield.

| Módulo | Porta do shield | GPIO | Papel |
|---|---|---|---|
| Potenciômetro rotativo | A0 | 26 | Pedal do acelerador |
| Botão | A1 | 27 | Toque curto: troca tela · toque longo: troca mapa |
| LED | D16 | 16 | Centelha |
| LED | D18 | 18 | Bico injetor |
| Servo | D20 | 20 | Borboleta eletrônica |
| Buzzer passivo | UART0 | 1 | Som da ignição |
| LCD 16x2 | I2C1 | 6, 7 | Painel |

## Como usar

1. Grave o MicroPython na Pico e abra o Thonny.
2. Salve na Pico todos os arquivos de [`pico/`](pico/) (inclusive os 3 `.csv`) e a biblioteca
   `lcd1602.py` do *Beginner's Guide for Raspberry Pi Pico* (Seeed Studio).
3. Rode `teste_hardware.py` para conferir cada módulo.
4. Rode `main.py`. O motor dá partida sozinho e fica em marcha lenta (~1.500 rpm).

Controles:

- **Pedal**: gire o potenciômetro.
- **Toque longo no botão**: alterna entre os modos de ensaio
  `BOM` → `POBRE` (mapa 25% pobre, sem sonda) → `POBRE+SONDA` (mapa pobre com correção lambda).
- **Toque curto**: troca a tela do LCD (RPM e lambda · injeção e avanço · duty do bico e estado ·
  falhas e desempenho do laço).
- **Falha do pedal**: gire até o início do curso; a borboleta fecha e o LCD mostra `FALHA PEDAL`.

Toda a calibração (pinos, limitador, ganhos dos controladores, limites do pedal) fica em
[`pico/config.py`](pico/config.py).

### Telemetria e gráficos

```bash
pip install pyserial matplotlib
python pc/captura.py                    # grava a serial em sessao_AAAAMMDD_HHMMSS/ (feche o Thonny antes)
python pc/graficos.py sessao_...        # gera as figuras e um resumo numérico
python pc/graficos.py --log log.csv     # ou a partir do log baixado da flash
```

### Mapas

```bash
python pc/gerar_mapas.py
```

Faz o papel do dinamômetro: varre o modelo em cada ponto da grade e grava a injeção que dá
λ = 1 (`mapa_inj.csv`), a versão 25% pobre (`mapa_inj_pobre.csv`) e o avanço de melhor torque
(`mapa_ign.csv`).

### Rodar sem a placa

O mesmo `main.py` roda no PC com o hardware substituído por módulos falsos (`machine`, `lcd1602`)
e um relógio simulado, num cenário de 44 s que passa pelos três modos e pela falha do pedal:

```bash
python teste/rodar.py /tmp/sim > serial.txt
python pc/captura.py --arquivo serial.txt --saida /tmp/sim/sessao
python pc/graficos.py /tmp/sim/sessao
```

Foi assim que a lógica foi validada e afinada antes de ir para a placa.

## Resultados (execução simulada)

| Modo | 3.000 → 9.000 rpm | Centelhas que falharam | Lambda média | Correção final |
|---|---|---|---|---|
| BOM | 0,90 s | 0% | 1,02 | 0% |
| POBRE | não chega (máx. 6.000 rpm em 3 s) | 29% | 1,40 | desligada |
| POBRE+SONDA | 0,90 s | 0% | 1,06 | +33% |

A correção de +33% é o valor teórico para um mapa 25% pobre (1/0,75 − 1).

![Visão geral do ensaio simulado](docs/img/fig1_visao_geral.png)

![Mapa de injeção com os pontos de operação do ensaio](docs/img/fig3_mapa_injecao.png)

## Estrutura

```
pico/
  main.py            laço principal: Timer de 5 ms e escalonamento das tarefas
  ecu.py             lógica da ECU, sem acesso a hardware
  motor.py           modelo simulado do motor (não faz parte da ECU)
  mapas.py           leitura dos CSV e interpolação bilinear
  hw.py              pedal, servo, ignição, LED do bico, botão, LCD
  filtros.py         média móvel e histerese
  logger.py          telemetria em CSV (flash e serial)
  config.py          pinos e calibração
  mapa_*.csv         mapas de injeção e ignição
  teste_hardware.py  teste de cada módulo
pc/
  captura.py         grava a telemetria da serial
  graficos.py        figuras e resumo numérico
  gerar_mapas.py     gera os mapas a partir do modelo
teste/
  simulador.py       hardware falso para rodar no PC
  rodar.py           executa o cenário de teste
  afinar.py          ECU + motor sem hardware, para ajuste de parâmetros
docs/img/            figuras do README
```

## Limitações

- O motor é um modelo de valor médio com coeficientes plausíveis, não calibrado num motor real.
- Os sensores do motor (RPM e sonda lambda) também são simulados e chegam à ECU como variáveis,
  não como sinais elétricos.
- Não há sensor de posição da borboleta; o modelo assume que o servo chega ao ângulo comandado.
- Um único potenciômetro como pedal: o diagnóstico se limita a cabo solto (ECUs reais comparam
  dois sensores).
- Os pulsos de centelha e injeção têm a frequência certa, mas a fase não é alinhada ao ângulo do
  virabrequim.

## Autor

Danilo Djovano Selli Junior · [GitHub](https://github.com/DaniloSelliJunior)

## Licença

MIT. Veja [LICENSE](LICENSE).
