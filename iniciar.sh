#!/usr/bin/env bash
# Sobe o sistema inteiro com um comando:
#   1. Node-RED já carregando nodered/flows.json (sem Import nem Deploy)
#   2. controlador fuzzy + planta publicando no MQTT
# Ctrl+C encerra os dois.
#
# Uso: ./iniciar.sh [ts] [prefixo]
#   ./iniciar.sh                    -> Ts = 0.5 s, prefixo c213/secador-cafe
#   ./iniciar.sh 1 c213/grupo7      -> tempo real, prefixo do grupo 7

set -e
cd "$(dirname "$0")"

TS="${1:-0.5}"
PREFIXO="${2:-c213/secador-cafe}"

if lsof -iTCP:1880 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Já existe algo na porta 1880 (outro Node-RED aberto?). Feche-o e rode de novo."
    exit 1
fi

# Edições feitas no editor + Deploy são gravadas direto em nodered/flows.json,
# então não é preciso exportar o fluxo depois.
node-red nodered/flows.json > nodered/node-red.log 2>&1 &
NR_PID=$!
trap 'kill $NR_PID 2>/dev/null; echo; echo "Node-RED encerrado."' EXIT

echo "Iniciando Node-RED..."
until curl -s -o /dev/null http://127.0.0.1:1880/dashboard/secador; do sleep 0.5; done
echo "Dashboard: http://localhost:1880/dashboard/secador"
echo "Editor:    http://localhost:1880"
open http://localhost:1880/dashboard/secador 2>/dev/null || true

source .venv/bin/activate
cd python
python controlador_mqtt.py --ts "$TS" --prefixo "$PREFIXO"
