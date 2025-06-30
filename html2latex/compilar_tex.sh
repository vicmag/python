#!/bin/bash

# Verifica argumentos
if [ $# -ne 1 ]; then
    echo "Uso: $0 <carpeta_con_tex>"
    exit 1
fi

INPUT_DIR="$1"

# Verifica que la carpeta exista
if [ ! -d "$INPUT_DIR" ]; then
    echo "La carpeta '$INPUT_DIR' no existe."
    exit 1
fi

# Habilita errores y salida detallada
set -e

# Busca archivos .tex
shopt -s nullglob
TEXFILES=("$INPUT_DIR"/*.tex)

if [ ${#TEXFILES[@]} -eq 0 ]; then
    echo "❌ No se encontraron archivos .tex en '$INPUT_DIR'."
    exit 1
fi

# Compilar cada archivo
for texfile in "${TEXFILES[@]}"; do
    echo "📄 Compilando: $texfile"
    xelatex -shell-escape -output-directory="$INPUT_DIR" "$texfile"
done

echo "✅ Todos los archivos .tex fueron compilados."
