# config.py - parametros da ECU de bancada (pinos, taxas, calibracao)

# ---------------- Pinos (Grove Shield for Pi Pico) ----------------
# LCD 16x2 .............. I2C1  (SDA=GP6, SCL=GP7)
# Pedal (potenciometro) . A0    (GP26, ADC0)
# Botao ................. A1    (GP27, usado como entrada digital)
# LED da centelha ....... D16   (GP16, PWM fatia 0 canal A)
# LED do bico injetor ... D18   (GP18, PWM fatia 1 canal A)
# Servo (borboleta) ..... D20   (GP20, PWM fatia 2)
# Buzzer (ignicao) ...... UART0 (sinal em GP1; se nao tocar, troque para 0)
# O buzzer (GP0/GP1) e o LED da centelha (GP16) ficam na MESMA fatia de PWM
# do RP2040 (fatia 0): compartilham a frequencia, entao som e LED andam juntos.
PINO_I2C_ID = 1
PINO_SDA = 6
PINO_SCL = 7
ADC_PEDAL = 0
PINO_BOTAO = 27
PINO_LED_CENTELHA = 16
PINO_LED_INJETOR = 18
PINO_SERVO = 20
PINO_BUZZER = 1

# ---------------- Temporizacao ----------------
TICK_MS = 5               # Timer de hardware: 200 Hz (passo do modelo do motor)
ECU_A_CADA = 2            # ECU roda a cada 2 ticks: 100 Hz
SERVO_A_CADA = 4          # servo atualizado a 50 Hz
REGISTRO_A_CADA = 20      # 1 linha de telemetria a cada 20 ticks: 10 Hz
LCD_PERIODO_MS = 250
LOG_A_CADA_MS = 500       # flash: 2 linhas/s
STATS_PERIODO_MS = 5000
MAX_ATRASO_TICKS = 40

# ---------------- Pedal (sensor APPS) ----------------
# Como em pedais reais, o curso util fica no MEIO da faixa eletrica, e
# leitura abaixo de 3% so acontece com cabo solto -> falha.
# O lado alto (curto com 3,3 V) fica DESATIVADO (101%): o potenciometro do kit
# chega a ~100% no fim de curso, e girar ate o fim e o gesto natural de
# "pe no fundo". Num sensor de pedal real, ele tambem seria verificado.
PEDAL_MIN = 10.0          # % do ADC que corresponde a pedal 0%
PEDAL_MAX = 90.0          # % do ADC que corresponde a pedal 100%
PEDAL_FALHA_BAIXO = 3.0
PEDAL_FALHA_ALTO = 101.0  # desativado (ver acima)
PEDAL_FALHA_MS = 100      # fora da faixa por 100 ms -> falha
PEDAL_RECUPERA_MS = 1000  # de volta a faixa por 1 s -> recupera
PEDAL_ZONA_MORTA = 2.0    # %
PEDAL_JANELA = 4          # media movel (40 ms a 100 Hz)

# ---------------- Borboleta eletronica ----------------
TPS_SLEW = 400.0          # %/s: velocidade maxima de abertura/fechamento
SERVO_ANG_FECHADA = 0     # graus do servo com borboleta fechada
SERVO_ANG_ABERTA = 90     # graus do servo com borboleta toda aberta

# ---------------- Marcha lenta (controle PI pela borboleta) ----------------
LENTA_RPM = 1500
LENTA_BASE = 10.0         # % de borboleta em lenta
LENTA_KP = 0.020          # % por rpm de erro
LENTA_KI = 0.010          # % por (rpm*s)
LENTA_MAX = 25.0

# ---------------- Motor, ignicao e limites ----------------
CILINDROS = 1             # monocilindrico 4 tempos: 1 centelha a cada 2 voltas
LIMITADOR_RPM = 9500
LIMITADOR_HIST = 200
DFCO_RPM = 2500           # corte de injecao em desaceleracao acima disso...
DFCO_VOLTA_RPM = 2000     # ...e volta a injetar abaixo disso

# ---------------- Correcao lambda (malha fechada) ----------------
LAMBDA_KI = 1.0           # fracao de correcao por (erro de lambda * s)
LAMBDA_TRIM_MAX = 0.40    # +-40%
LAMBDA_RPM_MIN = 1000
LAMBDA_ATRASO_MS = 2000   # sonda "aquecendo" apos a partida

# ---------------- Mapas e modos ----------------
# Toque longo no botao alterna entre os modos (para o experimento)
MODOS = (
    ("BOM", "mapa_inj.csv", True),
    ("POBRE", "mapa_inj_pobre.csv", False),
    ("POBRE+SONDA", "mapa_inj_pobre.csv", True),
)
MAPA_IGN = "mapa_ign.csv"

# ---------------- Som da ignicao ----------------
SOM_DUTY = 6000           # duty_u16 de cada centelha (~9%): som e LED da centelha
SOM_DUTY_DFCO = 1200      # mais baixo quando nao ha combustao (corte de injecao)
PWM_FREQ_MIN = 8          # o PWM do RP2040 nao vai abaixo de ~7,5 Hz

# ---------------- Botao ----------------
DEBOUNCE_MS = 40
TOQUE_LONGO_MS = 1000

# ---------------- Log em flash ----------------
LOG_ARQUIVO = "log.csv"
LOG_MAX_BYTES = 300000
LOG_FLUSH_LINHAS = 10
