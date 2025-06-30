#!/usr/bin/env python3
import os
import subprocess
import argparse
from pathlib import Path
import shutil

def find_chrome_mac():
    """Autodetecta Chrome/Chromium en macOS"""
    apps = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",  # Alternativa
    ]
    for app in apps:
        if os.path.exists(app):
            return app
    raise FileNotFoundError(
        "No se encontró Chrome/Chromium. Instálalo o usa --chrome-path."
    )

def convert_html_to_pdf(input_dir, output_dir, chrome_path):
    """Convierte archivos HTML a PDF usando Chrome Headless"""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    for html_file in Path(input_dir).glob("*.html"):
        pdf_path = Path(output_dir) / f"{html_file.stem}.pdf"
        
        cmd = [
            chrome_path,
            "--headless",
            "--disable-gpu",
            "--no-margins",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_file.absolute()}"
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            print(f"✅ {html_file.name} → {pdf_path.name}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Error en {html_file.name}: {e.stderr.strip()}")
        except Exception as e:
            print(f"⚠️ Error inesperado: {str(e)}")

def main():
    parser = argparse.ArgumentParser(
        description="Conversor HTML a PDF para macOS",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "input_dir", 
        help="Directorio con archivos HTML",
        default="./",
        nargs="?"
    )
    parser.add_argument(
        "output_dir",
        help="Directorio de salida para PDFs",
        default="./pdf_output",
        nargs="?"
    )
    parser.add_argument(
        "--chrome-path",
        help="Ruta personalizada a Chrome/Chromium",
        default=None
    )
    
    args = parser.parse_args()
    
    try:
        chrome_path = args.chrome_path or find_chrome_mac()
        print(f"🔍 Usando navegador: {chrome_path}")
        convert_html_to_pdf(args.input_dir, args.output_dir, chrome_path)
    except Exception as e:
        print(f"🚨 Error crítico: {str(e)}")
        print("\nSolución:")
        print("1. Instala Google Chrome desde https://www.google.com/chrome/")
        print("2. O especifica la ruta manualmente: --chrome-path='/ruta/a/Chrome'")
        print("3. Si usas Chromium: brew install --cask chromium")

if __name__ == "__main__":
    main()