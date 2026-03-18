"""
importar_libros.py
==================
Script para importar automáticamente libros desde archivos metadata.opf de Calibre.

Uso:
    python importar_libros.py /ruta/a/tu/biblioteca

    # Con modo de prueba (no guarda en BD):
    python importar_libros.py /ruta/a/tu/biblioteca --dry-run

    # Procesar solo un archivo de prueba:
    python importar_libros.py /ruta/a/tu/biblioteca --test
"""

import os
import sys
import django
import json
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from datetime import datetime

# ── Configurar Django ──────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'biblioteca.settings')
django.setup()

from django.core.files import File
from libros.models import Autor, Genero, Idioma, Libro

# ── Namespaces del OPF ─────────────────────────────────────────────────────────
NS = {
    'opf': 'http://www.idpf.org/2007/opf',
    'dc' : 'http://purl.org/dc/elements/1.1/',
}


def leer_opf(ruta_opf: Path) -> dict:
    datos = {
        'titulo'     : '',
        'autor'      : '',
        'fecha'      : None,
        'idioma'     : '',
        'generos'    : [],
        'descripcion': '',
        'paginas'    : None,
        'calibre_id' : None,
    }

    try:
        tree = ET.parse(ruta_opf)
        root = tree.getroot()
        meta = root.find('opf:metadata', NS)

        if meta is None:
            print(f'  ⚠️  Sin sección <metadata> en {ruta_opf}')
            return datos

        el = meta.find('dc:title', NS)
        if el is not None and el.text:
            datos['titulo'] = el.text.strip()

        el = meta.find('dc:creator', NS)
        if el is not None and el.text:
            datos['autor'] = el.text.strip()

        el = meta.find('dc:date', NS)
        if el is not None and el.text:
            fecha_str = el.text.strip()[:10]
            try:
                datos['fecha'] = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            except ValueError:
                try:
                    datos['fecha'] = datetime.strptime(fecha_str[:4], '%Y').date()
                except ValueError:
                    pass

        el = meta.find('dc:language', NS)
        if el is not None and el.text:
            datos['idioma'] = el.text.strip().lower()

        for el in meta.findall('dc:subject', NS):
            if el.text and el.text.strip():
                datos['generos'].append(el.text.strip())

        el = meta.find('dc:description', NS)
        if el is not None and el.text:
            datos['descripcion'] = el.text.strip()

        for el in meta.findall('dc:identifier', NS):
            scheme = el.get('{http://www.idpf.org/2007/opf}scheme', '')
            if scheme == 'calibre' and el.text:
                try:
                    datos['calibre_id'] = int(el.text.strip())
                except ValueError:
                    pass

        for meta_el in meta.findall('opf:meta', NS):
            name = meta_el.get('name', '')
            if name == 'calibre:user_metadata:#pages':
                content = meta_el.get('content', '')
                try:
                    content_json = json.loads(content)
                    valor = content_json.get('#value#')
                    if valor and int(valor) > 0:
                        datos['paginas'] = int(valor)
                except (json.JSONDecodeError, ValueError, TypeError):
                    pass

    except ET.ParseError as e:
        print(f'  ❌ Error al parsear XML: {e}')

    return datos


def guardar_libro(datos: dict, ruta_carpeta: Path, dry_run: bool = False) -> bool:
    if not datos['titulo']:
        print(f'  ⚠️  Sin título, omitiendo.')
        return False

    if dry_run:
        print(f'  [DRY RUN] "{datos["titulo"]}" por "{datos["autor"]}"')
        print(f'            Géneros: {datos["generos"]}')
        print(f'            Páginas: {datos["paginas"]} | Idioma: {datos["idioma"]}')
        return True

    if datos['calibre_id']:
        if Libro.objects.filter(calibre_id=datos['calibre_id']).exists():
            print(f'  ⏭️  Ya existe (calibre_id={datos["calibre_id"]}): {datos["titulo"]}')
            return False

    autor_obj = None
    if datos['autor']:
        autor_obj, creado = Autor.objects.get_or_create(nombre=datos['autor'])
        if creado:
            print(f'  👤 Nuevo autor: {datos["autor"]}')

    idioma_obj = None
    if datos['idioma']:
        idioma_obj = Idioma.obtener_o_crear(datos['idioma'])

    libro = Libro(
        titulo       = datos['titulo'],
        autor        = autor_obj,
        idioma       = idioma_obj,
        descripcion  = datos['descripcion'],
        fecha_pub    = datos['fecha'],
        paginas      = datos['paginas'],
        calibre_id   = datos['calibre_id'],
        ruta_archivo = str(ruta_carpeta),
    )

    ruta_cover = ruta_carpeta / 'cover.jpg'
    if ruta_cover.exists():
        with open(ruta_cover, 'rb') as f:
            libro.portada.save(
                f'cover_{datos["calibre_id"] or datos["titulo"]}.jpg',
                File(f), save=False
            )

    libro.save()

    for nombre_genero in datos['generos']:
        genero_obj, creado = Genero.objects.get_or_create(nombre=nombre_genero)
        libro.generos.add(genero_obj)
        if creado:
            print(f'  🏷️  Nuevo género: {nombre_genero}')

    print(f'  ✅ Importado: "{datos["titulo"]}" — {datos["autor"]}')
    return True


def escanear_biblioteca(ruta_raiz: str, dry_run: bool = False, solo_uno: bool = False):
    ruta_raiz = Path(ruta_raiz)

    if not ruta_raiz.exists():
        print(f'❌ La ruta no existe: {ruta_raiz}')
        sys.exit(1)

    print(f'\n📚 Escaneando: {ruta_raiz}')
    print('=' * 60)

    archivos_opf = sorted(ruta_raiz.rglob('metadata.opf'))
    total = len(archivos_opf)

    if total == 0:
        print('⚠️  No se encontraron archivos metadata.opf')
        return

    print(f'📄 Encontrados: {total} archivos metadata.opf\n')

    importados = 0
    omitidos   = 0
    errores    = 0

    for i, ruta_opf in enumerate(archivos_opf, 1):
        carpeta = ruta_opf.parent
        print(f'[{i}/{total}] {carpeta.name}')

        try:
            datos = leer_opf(ruta_opf)
            resultado = guardar_libro(datos, carpeta, dry_run=dry_run)
            if resultado:
                importados += 1
            else:
                omitidos += 1
        except Exception as e:
            print(f'  ❌ Error inesperado: {e}')
            errores += 1

        if solo_uno:
            print('\n🔍 Modo test: procesado solo el primer archivo.')
            break

    print('\n' + '=' * 60)
    print(f'✅ Importados : {importados}')
    print(f'⏭️  Omitidos   : {omitidos}')
    print(f'❌ Errores    : {errores}')
    print(f'📚 Total      : {total}')

    if dry_run:
        print('\n⚠️  Modo DRY RUN — no se guardó nada en la base de datos.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Importa libros desde metadata.opf de Calibre a Django'
    )
    parser.add_argument('ruta', help='Ruta a la carpeta raíz de la biblioteca')
    parser.add_argument('--dry-run', action='store_true',
                        help='Simula sin guardar en BD')
    parser.add_argument('--test', action='store_true',
                        help='Procesa solo el primer libro')

    args = parser.parse_args()

    escanear_biblioteca(
        ruta_raiz = args.ruta,
        dry_run   = args.dry_run,
        solo_uno  = args.test,
    )