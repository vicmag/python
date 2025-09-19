import os
import zipfile
import shutil
from PIL import Image
from xml.etree import ElementTree as ET
import io
import base64
import argparse  # Importar argparse para manejar argumentos de línea de comandos

def extract_all_pptx_images(pptx_path, output_folder, svg_format=True):
    """Extrae TODAS las imágenes de un PPTX, incluyendo las embebidas complejas"""
    
    # 1. Descomprimir el PPTX (es un ZIP)
    temp_dir = os.path.join(output_folder, "temp_pptx")
    with zipfile.ZipFile(pptx_path, 'r') as zip_ref:
        zip_ref.extractall(temp_dir)
    
    # 2. Buscar imágenes en todas las rutas posibles
    media_dir = os.path.join(temp_dir, "ppt", "media")
    slide_dirs = [
        os.path.join(temp_dir, "ppt", "slides"),
        os.path.join(temp_dir, "ppt", "slideMasters"),
        os.path.join(temp_dir, "ppt", "slideLayouts")
    ]
    
    # 3. Procesar imágenes estándar
    if os.path.exists(media_dir):
        for img_file in os.listdir(media_dir):
            if img_file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                process_image(
                    os.path.join(media_dir, img_file),
                    os.path.join(output_folder, img_file),
                    svg_format
                )
    
    # 4. Procesar imágenes embebidas en slides (como objetos OLE)
    for slide_dir in slide_dirs:
        if os.path.exists(slide_dir):
            for root, _, files in os.walk(slide_dir):
                for file in files:
                    if file.endswith('.rels'):
                        process_embedded_images(
                            os.path.join(root, file),
                            temp_dir,
                            output_folder,
                            svg_format
                        )
    
    # 5. Limpiar
    shutil.rmtree(temp_dir)

def process_image(input_path, output_path, svg_format):
    """Convierte una imagen a SVG o guarda como original"""
    try:
        if svg_format:
            with Image.open(input_path) as img:
                create_svg_wrapper(img, output_path + ".svg")
        else:
            shutil.copy(input_path, output_path)
    except Exception as e:
        print(f"Error procesando {input_path}: {str(e)}")

def process_embedded_images(rels_file, pptx_dir, output_dir, svg_format):
    """Busca referencias a imágenes embebidas en archivos .rels"""
    try:
        tree = ET.parse(rels_file)
        root = tree.getroot()
        
        for rel in root.findall('{http://schemas.openxmlformats.org/package/2006/relationships}Relationship'):
            if "image" in rel.get('Type', ''):
                embed_path = os.path.normpath(
                    os.path.join(
                        os.path.dirname(rels_file),
                        rel.get('Target')
                    )
                )
                
                if os.path.exists(embed_path):
                    img_name = f"embedded_{os.path.basename(embed_path)}"
                    process_image(
                        embed_path,
                        os.path.join(output_dir, img_name),
                        svg_format
                    )
    except Exception as e:
        print(f"Error procesando {rels_file}: {str(e)}")
    except Exception as e:
        print(f"Error procesando {rels_file}: {str(e)}")

def create_svg_wrapper(pil_image, output_path):
    """Crea un SVG que envuelve la imagen original"""
    dwg = ET.Element('svg', width=str(pil_image.width), 
                   height=str(pil_image.height),
                   xmlns="http://www.w3.org/2000/svg")
    
    buffered = io.BytesIO()
    pil_image.save(buffered, format="PNG")
    img_base64 = base64.b64encode(buffered.getvalue()).decode()
    
    ET.SubElement(dwg, 'image', {
        'width': '100%',
        'height': '100%',
        'href': f"data:image/png;base64,{img_base64}"
    })
    
    ET.ElementTree(dwg).write(output_path, encoding='utf-8', xml_declaration=True)

if __name__ == "__main__":
    # Configurar argparse para capturar argumentos desde la línea de comandos
    parser = argparse.ArgumentParser(description="Extrae imágenes de un archivo PPTX y las guarda en un directorio.")
    parser.add_argument("pptx_file", help="Ruta al archivo PPTX de entrada.")
    parser.add_argument("output_folder", help="Directorio de salida para las imágenes extraídas.")
    parser.add_argument("--svg", action="store_true", help="Convertir imágenes a formato SVG (opcional).")
    
    args = parser.parse_args()
    
    # Crear el directorio de salida si no existe
    if not os.path.exists(args.output_folder):
        os.makedirs(args.output_folder)
    
    # Llamar a la función principal con los argumentos proporcionados
    extract_all_pptx_images(args.pptx_file, args.output_folder, svg_format=args.svg)
    print(f"Todas las imágenes exportadas a {args.output_folder}")