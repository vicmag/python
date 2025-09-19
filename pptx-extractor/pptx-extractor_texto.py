import sys
from pptx import Presentation

def extract_text_with_styles_and_bullets(pptx_path, output_txt_path):
    prs = Presentation(pptx_path)
    lines = []

    for slide_number, slide in enumerate(prs.slides, start=1):
        lines.append(f"Diapositiva {slide_number}")
        lines.append("=" * 40)

        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue

            for paragraph in shape.text_frame.paragraphs:
                paragraph_fragments = []

                for run in paragraph.runs:
                    text = run.text.strip()
                    if not text:
                        continue

                    # Aplicar estilos
                    styled_text = text
                    if run.font.bold:
                        styled_text = f"*{styled_text}*"
                    if run.font.italic:
                        styled_text = f"_{styled_text}_"
                    if run.font.underline:
                        styled_text = f"~{styled_text}~"

                    paragraph_fragments.append(styled_text)

                if paragraph_fragments:
                    line = ' '.join(paragraph_fragments)

                    # Detectar si es una viñeta (usamos el nivel)
                    if paragraph.level >= 1:
                        indent = '  ' * paragraph.level
                        line = f"{indent}- {line}"

                    lines.append(line)

        lines.append("")  # Separador entre diapositivas

    # Guardar archivo
    with open(output_txt_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Uso: python pptx_to_txt.py <archivo_pptx> <archivo_salida.txt>")
        sys.exit(1)

    pptx_file = sys.argv[1]
    txt_file = sys.argv[2]

    try:
        extract_text_with_styles_and_bullets(pptx_file, txt_file)
        print(f"Archivo de texto generado exitosamente: {txt_file}")
    except Exception as e:
        print(f"Error: {str(e)}")
