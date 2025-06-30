import csv
import os
import re
from html import unescape

# Configuración
input_csv = 'lecciones_19.csv'
output_dir = 'lecciones_exportadas'

# Crear directorio de salida
os.makedirs(output_dir, exist_ok=True)

def clean_filename(text):
    """Limpia el texto para usarlo como nombre de archivo"""
    # Decodificar entidades HTML
    text = unescape(text)
    # Eliminar etiquetas HTML
    text = re.sub(r'<[^>]+>', '', text)
    # Reemplazar caracteres no válidos
    text = re.sub(r'[^\w\-_\. ]', '', text)
    # Reemplazar espacios con guiones bajos
    text = text.replace(' ', '_')
    # Limitar longitud
    return text[:100]

# Procesar el archivo CSV
with open(input_csv, 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile, delimiter='|')
    
    for row in reader:
        try:
            # Obtener datos de la fila
            page_id = row['id']
            lesson_name = clean_filename(row['lesson_name'])
            page_title = clean_filename(row['page_title'])
            content = row['html_content']
            
            # Crear nombre de archivo seguro
            filename = f"leccion_{lesson_name}_pagina_{page_id}_{page_title}.html"
            filepath = os.path.join(output_dir, filename)
            
            # Escribir contenido HTML
            with open(filepath, 'w', encoding='utf-8') as htmlfile:
                # Añadir estructura HTML básica si es necesario
                htmlfile.write('<!DOCTYPE html>\n<html>\n<head>\n')
                htmlfile.write('<meta charset="UTF-8">\n')
                htmlfile.write(f'<title>{page_title}</title>\n')
                htmlfile.write('</head>\n<body>\n')
                htmlfile.write(content)
                htmlfile.write('\n</body>\n</html>')
            
            print(f"Archivo creado: {filename}")
            
        except Exception as e:
            print(f"Error procesando fila {row}: {str(e)}")

print("Proceso completado.")