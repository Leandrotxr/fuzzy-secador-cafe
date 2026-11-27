# Controle Fuzzy da Temperatura de um Secador de Café

Trabalho Final de **C213 – Sistemas Embarcados** (Inatel, Prof. Samuel Baraldi Mafra).
Projeto e implementação de um controlador fuzzy PD (entradas: erro e variação do erro) para a temperatura do ar de secagem de um secador mecânico de café, com planta simulada, comunicação MQTT e dashboard em Node-RED.

## Integrantes

| Nome | Matrícula | Responsabilidade principal |
| --- | --- | --- |
| Leandro Teixeira | _a preencher_ | _a definir_ |
| _a preencher_ | _a preencher_ | _a definir_ |
| _a preencher_ | _a preencher_ | _a definir_ |

## Links

- Vídeo da apresentação (YouTube, não listado): _a preencher_
- Relatório técnico: [`relatorio/relatorio.pdf`](relatorio/relatorio.pdf) _(a gerar)_
- Guia de execução do trabalho: [`docs/guia_do_trabalho.md`](docs/guia_do_trabalho.md)

## Resumo do projeto

| Item | Valor |
| --- | --- |
| Variável controlada | temperatura do ar de secagem (20 a 55 °C) |
| Variável manipulada | potência da resistência (0 a 100 %) |
| Perturbações | temperatura externa (15 a 30 °C), abertura da porta, carga de café úmido |
| Set points | SP1 = 35 °C, SP2 = 40 °C, SP3 = 45 °C |
| Planta | T[k] = a·T[k−1] + b·u[k] + (1−a)·Tamb, com a = 0,90, b = 0,03, Tamb = 25 °C |
| Controlador | fuzzy PD Mamdani, 5 termos por variável, 25 regras, min/max, centroide (sem skfuzzy) |

## Estrutura do repositório

```
fuzzy-secador-cafe/
├── README.md                 # este arquivo
├── docs/
│   ├── guia_do_trabalho.md   # guia passo a passo (também em PDF)
│   ├── guia_do_trabalho.pdf
│   ├── historico_conversa_ia.md  # registro do uso de IA (exigido pelo enunciado)
│   └── figuras/arquitetura.png
├── relatorio/
│   ├── secoes/               # texto de cada seção do relatório, escrito durante o trabalho
│   │   └── 01_aplicacao.md
│   ├── figuras/
│   └── relatorio.pdf         # versão final (a gerar)
├── python/                   # planta, fuzzy, controlador MQTT e análise
│   └── requirements.txt
├── esp32/secador_fuzzy/      # versão embarcada (.ino) e diagram.json do Wokwi (opcional)
├── nodered/                  # flows.json exportado do dashboard
└── dados/                    # ensaios gravados em CSV (sp1.csv, sp2.csv, sp3.csv)
```

## Como executar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r python/requirements.txt
cd python

python planta.py                 # calibração + ensaio em malha aberta
python fuzzy.py                  # verificação das regras + exemplo passo a passo
python graficos_pertinencia.py   # figuras das funções de pertinência
python simulacao.py              # ensaios offline nos 3 SPs e perturbação -> dados/*.csv
python analise.py                # métricas (tr, ts, Mp, ess) e gráficos -> relatorio/figuras/

python controlador_mqtt.py --prefixo c213/grupoX            # tempo real, Ts = 1 s
python controlador_mqtt.py --ts 0.2 --gravar ../dados/ensaio.csv   # acelerado e gravando
```

### Dashboard (Node-RED + Dashboard 2.0)

```bash
npm install -g --unsafe-perm node-red          # uma vez
cd ~/.node-red && npm install @flowfuse/node-red-dashboard   # uma vez (ou Menu → Manage palette)
node-red
```

Depois disso, tudo sobe com um comando, na raiz do repositório:

```bash
./iniciar.sh                     # Ts = 0,5 s, prefixo c213/grupoX
./iniciar.sh 1 c213/grupo7       # tempo real e prefixo do grupo
```

O script abre o Node-RED já com `nodered/flows.json` carregado (sem Import nem Deploy), abre o dashboard em `http://localhost:1880/dashboard/secador` e roda o controlador. Ctrl+C encerra tudo. Alterações feitas no editor e implantadas com Deploy são gravadas direto em `nodered/flows.json`.

Sem o script: `node-red nodered/flows.json` em um terminal e `python controlador_mqtt.py --ts 0.5` em outro.

> Antes de importar, troque `grupoX` pelo número do grupo no `flows.json` (buscar e substituir) e use o mesmo valor no `--prefixo` do controlador.

## Tópicos MQTT

Broker: `broker.hivemq.com:1883`

| Tópico | Publicado por | Conteúdo |
| --- | --- | --- |
| `c213/grupoX/telemetria` | controlador | JSON `{k, pv, sp, e, de, u}` a cada passo |
| `c213/grupoX/setpoint` | dashboard | valor do set point ativo |
| `c213/grupoX/perturbacao` | dashboard | degrau de temperatura (ex.: `-3`) |

## Uso de IA

Conforme as regras do trabalho, o uso de IA está declarado em [`docs/historico_conversa_ia.md`](docs/historico_conversa_ia.md) e será resumido no relatório.
