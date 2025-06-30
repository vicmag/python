#!/usr/bin/env python3
from weasyprint import HTML
import os
import argparse
from pathlib import Path

def convert_html_to_pdf(input_dir, output_dir):
    """Convierte archivos HTML a PDF usando WeasyPrint"""
    # Crear directorio de salida si no existe
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Procesar cada archivo HTML
    for html_file in Path(input_dir).glob("*.html"):
        pdf_path = Path(output_dir) / f"{html_file.stem}.pdf"
        
        try:
            HTML(html_file).write_pdf(pdf_path)
            print(f"✅ Convertido: {html_file.name} -> {pdf_path.name}")
        except Exception as e:
            print(f"❌ Error al convertir {html_file.name}: {str(e)}")

def main():
    # Configurar argumentos de línea de comandos
    parser = argparse.ArgumentParser(
        description="Convertir archivos HTML a PDF usando WeasyPrint",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "input_dir",
        help="Directorio con los archivos HTML de entrada"
    )
    parser.add_argument(
        "output_dir",
        help="Directorio de salida para los archivos PDF"
    )
    
    args = parser.parse_args()
    
    # Verificar si el directorio de entrada existe
    if not Path(args.input_dir).exists():
        print(f"❌ Error: El directorio de entrada '{args.input_dir}' no existe")
        return
    
    # Ejecutar la conversión
    convert_html_to_pdf(args.input_dir, args.output_dir)
    print("🎉 Conversión completada")

if __name__ == "__main__":
    main()