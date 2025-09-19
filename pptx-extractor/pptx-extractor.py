import sys
from pptx import Presentation
from pptx.dml.color import RGBColor

def extract_formatted_text_to_rtf(pptx_path, output_rtf_path):
    prs = Presentation(pptx_path)
    
    # Encabezado RTF básico con tabla de colores
    rtf_content = [
        r'{\rtf1\ansi\ansicpg1252\deff0\deflang1034',
        r'{\colortbl;\red0\green0\blue0;'  # Color 0: negro por defecto, Color 1: primer color encontrado
    ]
    
    # Lista para almacenar colores únicos
    color_table = {}
    next_color_index = 2  # Comenzamos desde el índice 2 porque 0 y 1 están ocupados
    
    def get_color_index(color):
        nonlocal next_color_index
        if color is None:
            return 0
        
        if isinstance(color, RGBColor):
            color_key = (color[0], color[1], color[2])
        else:
            # Para colores de esquema, usamos negro por defecto
            return 0
        
        if color_key not in color_table:
            color_table[color_key] = next_color_index
            rtf_content.append(f'\\red{color[0]}\\green{color[1]}\\blue{color[2]};')
            next_color_index += 1
        
        return color_table[color_key]
    
    for slide_number, slide in enumerate(prs.slides, start=1):
        rtf_content.append(f'\n\\pard\\sb100\\sa100\\b\\f0\\fs28 Diapositiva {slide_number}\\b0\\par\n')
        
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
                
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    text = run.text.strip()
                    if not text:
                        continue
                    
                    # Inicio formato RTF
                    rtf_run = []
                    
                    # Aplicar formatos
                    if run.font.bold:
                        rtf_run.append(r'\b')
                    if run.font.italic:
                        rtf_run.append(r'\i')
                    if run.font.underline:
                        rtf_run.append(r'\ul')
                    
                    # Tamaño de fuente (RTF usa medios puntos)
                    if run.font.size:
                        font_size = int(run.font.size.pt * 2)
                        rtf_run.append(f'\\fs{font_size}')
                    
                    # Manejo de color (RGB o SchemeColor)
                    if run.font.color and hasattr(run.font.color, 'rgb'):
                        color_index = get_color_index(run.font.color.rgb)
                        rtf_run.append(f'\\cf{color_index}')
                    else:
                        rtf_run.append(r'\cf0')  # Negro por defecto
                    
                    # Texto escapado para RTF
                    escaped_text = text.replace('\\', '\\\\').replace('{', '\\{').replace('}', '\\}')
                    
                    # Construir el fragmento RTF
                    rtf_content.append(''.join(rtf_run) + f' {escaped_text}')
                    
                    # Resetear formatos
                    rtf_content.append(r'\b0\i0\ul0\cf0\fs24')
                
                # Fin de párrafo
                rtf_content.append(r'\par')
    
    # Cierre del documento RTF
    rtf_content.append('}')
    
    # Unir todas las partes del RTF
    full_rtf = ''.join(rtf_content)
    
    # Escribir archivo RTF
    with open(output_rtf_path, 'w', encoding='utf-8') as f:
        f.write(full_rtf)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Uso: python pptx_to_rtf.py <archivo_pptx> <archivo_salida.rtf>")
        sys.exit(1)
    
    pptx_file = sys.argv[1]
    rtf_file = sys.argv[2]
    
    try:
        extract_formatted_text_to_rtf(pptx_file, rtf_file)
        print(f"Archivo RTF generado exitosamente: {rtf_file}")
    except Exception as e:
        print(f"Error: {str(e)}")