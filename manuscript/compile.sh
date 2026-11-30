#!/usr/bin/env bash
# The repository has two IEEE articles. Each source archive names its entry main.tex.
set -euo pipefail
cd -- "$(dirname -- "$0")"
entry=${1:-main.tex}
case "$entry" in
    main.tex|certificate_lineage.tex) ;;
    *) echo "Usage: bash compile.sh [main.tex|certificate_lineage.tex]" >&2; exit 2 ;;
esac
if [[ ! -f "$entry" ]]; then
    echo "Missing $entry. Use main.tex when building from a source archive." >&2
    exit 1
fi
if command -v tectonic >/dev/null; then
    tectonic "$entry"
elif command -v pdflatex >/dev/null && command -v bibtex >/dev/null; then
    pdflatex -halt-on-error -interaction=nonstopmode "$entry"
    bibtex "${entry%.tex}"
    pdflatex -halt-on-error -interaction=nonstopmode "$entry"
    pdflatex -halt-on-error -interaction=nonstopmode "$entry"
else
    echo "Install Tectonic or a TeX distribution with pdflatex and BibTeX." >&2
    exit 1
fi
echo "Built ${entry%.tex}.pdf"
