import os
import requests
from bs4 import BeautifulSoup
from requests.packages.urllib3.exceptions import InsecureRequestWarning

# Configuración
MOODLE_URL = "https://moodle.mexicocentral.cloudapp.azure.com"
LOGIN_URL = f"{MOODLE_URL}/login/index.php"
COURSE_URL = f"{MOODLE_URL}/course/view.php?id=3"  # Reemplaza XX
USERNAME = "vmarquez"
PASSWORD = "Vicmag314#"
DOWNLOAD_FOLDER = "moodle_lessons_complete"

# Desactivar advertencias SSL
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

def create_folder(path):
    """Crea una carpeta si no existe."""
    if not os.path.exists(path):
        os.makedirs(path)
        print(f"Carpeta creada: {path}")

def login_to_moodle(session):
    """Inicia sesión en Moodle."""
    login_page = session.get(LOGIN_URL, verify=False)
    soup = BeautifulSoup(login_page.text, 'html.parser')
    token = soup.find('input', {'name': 'logintoken'})['value']
    
    login_data = {
        'username': USERNAME,
        'password': PASSWORD,
        'logintoken': token
    }
    session.post(LOGIN_URL, data=login_data, verify=False)
    print("✓ Sesión iniciada")
    return session

def get_lesson_links(session, course_url):
    """Obtiene enlaces a todas las lecciones del curso."""
    course_page = session.get(course_url, verify=False)
    soup = BeautifulSoup(course_page.text, 'html.parser')
    return [a['href'] for a in soup.find_all('a', href=lambda href: href and 'mod/lesson/view.php?id=' in href)]

def extract_all_pages_from_menu(session, lesson_url):
    """Extrae TODAS las páginas del menú lateral de la lección."""
    lesson_page = session.get(lesson_url, verify=False)
    soup = BeautifulSoup(lesson_page.text, 'html.parser')
    
    # Busca el menú lateral que contiene los enlaces a las páginas
    menu = soup.find('div', class_='menuwrapper')
    if not menu:
        print("¡No se encontró el menú de páginas!")
        return []
    
    # Extrae todos los enlaces de las páginas
    page_links = []
    for link in menu.find_all('a', href=True):
        if 'pageid=' in link['href']:
            full_url = link['href'] if link['href'].startswith('http') else f"{MOODLE_URL}/{link['href'].lstrip('/')}"
            page_links.append({
                'url': full_url,
                'title': link.text.strip(),
                'pageid': full_url.split('pageid=')[1].split('&')[0]
            })
    
    return page_links

def download_lesson_pages(session, lesson_url, output_folder):
    """Descarga TODAS las páginas de una lección."""
    # Extraer información de la lección
    lesson_id = lesson_url.split('id=')[1].split('&')[0]
    lesson_page = session.get(lesson_url, verify=False)
    soup = BeautifulSoup(lesson_page.text, 'html.parser')
    
    # Nombre de la lección (sanitizado)
    lesson_name = soup.find('h1').text.strip() if soup.find('h1') else f"Leccion_{lesson_id}"
    lesson_name = "".join(c if c.isalnum() else "_" for c in lesson_name)
    lesson_folder = os.path.join(output_folder, lesson_name)
    create_folder(lesson_folder)
    
    # Obtener todas las páginas del menú
    pages = extract_all_pages_from_menu(session, lesson_url)
    
    if not pages:
        print("No se encontraron páginas en el menú")
        return
    
    print(f"Encontradas {len(pages)} páginas en la lección")
    
    # Descargar cada página
    for page in pages:
        try:
            page_content = session.get(page['url'], verify=False).text
            filename = os.path.join(lesson_folder, f"{page['pageid']}_{page['title']}.html")
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(page_content)
            print(f"Descargado: {filename}")
        except Exception as e:
            print(f"Error al descargar {page['url']}: {str(e)}")

if __name__ == "__main__":
    create_folder(DOWNLOAD_FOLDER)
    session = requests.Session()
    session.verify = False
    
    # Iniciar sesión
    logged_in_session = login_to_moodle(session)
    
    # Obtener lecciones del curso
    lesson_links = get_lesson_links(logged_in_session, COURSE_URL)
    print(f"Encontradas {len(lesson_links)} lecciones.")
    
    # Descargar cada lección (puedes comentar este loop para probar con una lección específica)
    for lesson_link in lesson_links:
        print(f"\nProcesando lección: {lesson_link}")
        download_lesson_pages(logged_in_session, lesson_link, DOWNLOAD_FOLDER)
    
    # Alternativa: Probar con una lección específica
    # test_url = "https://moodle.mexicocentral.cloudapp.azure.com/mod/lesson/view.php?id=35"
    # download_lesson_pages(logged_in_session, test_url, DOWNLOAD_FOLDER)
    
    print("\n¡Descarga completada!")