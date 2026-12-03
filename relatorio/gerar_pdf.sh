#!/usr/bin/env bash
# Gera relatorio/relatorio.pdf a partir de relatorio/secoes/*.md
#
# Precisa de pandoc e xelatex (no Windows: winget install JohnMacFarlane.Pandoc
# e winget install MiKTeX.MiKTeX). Rode de qualquer pasta:
#   bash relatorio/gerar_pdf.sh
#
# O pandoc gera o .tex e o xelatex compila dentro de relatorio/, para os caminhos
# figuras/... das figuras em LaTeX funcionarem. O xelatex roda duas vezes para
# resolver os \ref das figuras e tabelas.

set -e
cd "$(dirname "$0")"

for prog in pandoc xelatex; do
    if ! command -v "$prog" >/dev/null 2>&1; then
        echo "Erro: $prog não encontrado no PATH." >&2
        exit 1
    fi
done

SECOES=(
    00_capa
    01_aplicacao
    02_estudo_sistema_setpoints
    04_projeto_fuzzy
    08_planta_implementacao
    09_dashboard
    10_resultados
    11_explicacao_planta
    12_conclusao
    13_uso_ia
    14_referencias
)

ARQUIVOS=()
for s in "${SECOES[@]}"; do
    ARQUIVOS+=("secoes/$s.md")
done

pandoc "${ARQUIVOS[@]}" \
    --from markdown \
    --metadata-file estilo.yaml \
    --standalone \
    --output relatorio.tex

for passada in 1 2; do
    if ! xelatex -interaction=nonstopmode -halt-on-error relatorio.tex > /dev/null; then
        echo "Erro do xelatex (passada $passada). Veja relatorio/relatorio.log" >&2
        exit 1
    fi
done

rm -f relatorio.aux relatorio.out relatorio.toc relatorio.tex
echo "PDF gerado em relatorio/relatorio.pdf"
grep -E "LaTeX Warning: (Reference|There were undefined)" relatorio.log || true
rm -f relatorio.log
