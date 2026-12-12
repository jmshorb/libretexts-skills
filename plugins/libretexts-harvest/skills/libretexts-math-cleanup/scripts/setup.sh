#!/bin/bash
# Installs MathJax 4 and Speech Rule Engine (the versions LibreTexts serves) for audit.mjs.
# Location: $LT_MATH_NODE_MODULES's parent, default ~/.cache/libretexts-math-cleanup
set -e
DIR="${LT_MATH_NODE_MODULES:-$HOME/.cache/libretexts-math-cleanup/node_modules}"; DIR="$(dirname "$DIR")"
mkdir -p "$DIR" && cd "$DIR"
[ -f package.json ] || echo '{"name":"libretexts-math-cleanup-deps","private":true,"type":"module"}' > package.json
if [ -d node_modules/@mathjax/src ] && [ "$1" != "--force" ]; then echo "MathJax already installed in $DIR"; exit 0; fi
npm install --no-audit --no-fund @mathjax/src@4.1.3
echo "Installed MathJax $(node -p "require('./node_modules/@mathjax/src/package.json').version") in $DIR"
