import os
import sys
from bs4 import BeautifulSoup
import html2text

TEX_PREAMBLE = r"""
\documentclass[12pt]{article}
\usepackage[spanish]{babel}
\usepackage{fontspec}
\usepackage[margin=2.5cm]{geometry}
\usepackage{minted}
\usepackage{hyperref}
\usepackage{xcolor}
\setmainfont{Times New Roman}
\title{@@TITULO@@}
\author{}
\date{}

\begin{document}
\maketitle
"""

TEX_END = r"\end{document}"

def extraer_titulo(html):
    soup = BeautifulSoup(html, 'html.parser')
    title_tag = soup.find("title")
    if title_tag:
        return title_tag.text.strip()
    h1 = soup.find("h1")
    return h1.text.strip() if h1 else "Documento sin título"

def limpiar_nombre(nombre):
    return nombre.replace(" ", "_").replace(".", "_")

def convertir_html_a_tex(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()
    titulo = extraer_titulo(html)
    markdown = html2text.html2text(html)
    cuerpo = r"\begin{minted}[fontsize=\small]{text}" + "\n" + markdown + r"\end{minted}"
    preambulo = TEX_PREAMBLE.replace("@@TITULO@@", titulo)
    return preambulo + "\n" + cuerpo + "\n" + TEX_END

def procesar_archivos(input_dir, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    for file in os.listdir(input_dir):
        if file.endswith(".html"):
            input_path = os.path.join(input_dir, file)
            print(f"Convirtiendo {file}...")
            tex_content = convertir_html_a_tex(input_path)
            base = os.path.splitext(file)[0]
            tex_filename = limpiar_nombre(base) + ".tex"
            output_path = os.path.join(output_dir, tex_filename)
            with open(output_path, 'w', encoding='utf-8') as out:
                out.write(tex_content)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Uso: python convertir_html_a_tex.py <carpeta_html> <carpeta_salida>")
        sys.exit(1)

    input_folder = sys.argv[1]
    output_folder = sys.argv[2]
    procesar_archivos(input_folder, output_folder)
