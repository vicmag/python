import json
import os
from datetime import datetime, timedelta
import uuid

class CloudKitTransformer:
    def __init__(self, export_dir):
        print(f"📂 Directorio de exportación: {export_dir}")
        
        if not os.path.exists(export_dir):
            print(f"❌ Error: El directorio {export_dir} no existe!")
            exit(1)
        
        self.export_dir = export_dir
        self.output_dir = os.path.join(export_dir, 'cloudkit_ready')
        
        print(f"📁 Directorio de salida: {self.output_dir}")
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Cache para mapear IDs originales a recordNames de CloudKit
        self.category_id_map = {}
        
        print("✅ Transformador inicializado")
    
    def transform_all_data(self):
        print("\n" + "=" * 60)
        print("🔄 TRANSFORMANDO DATOS PARA CLOUDKIT")
        print("=" * 60)
        
        # Transformar categorías primero
        print("\n📦 Transformando CATEGORÍAS...")
        categories_data = self.load_json_file(os.path.join(self.export_dir, 'categories.json'))
        if categories_data:
            categories_transformed = self.transform_categories(categories_data)
        else:
            print("   ❌ No se pudieron cargar categorías")
            return
        
        # Transformar transacciones
        print("\n📦 Transformando TRANSACCIONES...")
        transactions_data = self.load_json_file(os.path.join(self.export_dir, 'transactions.json'))
        if transactions_data:
            transactions_transformed = self.transform_transactions(transactions_data)
        else:
            print("   ❌ No se pudieron cargar transacciones")
            return
        
        # Transformar configuración de usuario
        print("\n📦 Transformando CONFIGURACIÓN DE USUARIO...")
        user_settings_data = self.load_json_file(os.path.join(self.export_dir, 'user_settings.json'))
        if user_settings_data:
            user_settings_transformed = self.transform_user_settings(user_settings_data)
        
        print("\n" + "=" * 60)
        print("🎉 ¡Transformación completada!")
        self.show_summary()
        self.create_import_instructions()
    
    def load_json_file(self, file_path):
        """Carga datos desde un archivo JSON"""
        if not os.path.exists(file_path):
            print(f"   ⚠️  Archivo no encontrado: {os.path.basename(file_path)}")
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Normalizar a lista
            if isinstance(data, dict):
                # Buscar propiedad que sea lista
                for key, value in data.items():
                    if isinstance(value, list):
                        return value
                return [data]
            elif isinstance(data, list):
                return data
            else:
                return None
                
        except Exception as e:
            print(f"   ❌ Error cargando {os.path.basename(file_path)}: {e}")
            return None
    
    def transform_categories(self, data):
        """Transforma categorías a formato CloudKit"""
        print("   🛠️  Transformando categorías...")
        
        transformed = []
        
        for i, item in enumerate(data):
            try:
                # Obtener ID original
                original_id = None
                if isinstance(item, dict):
                    if '_id' in item:
                        original_id = str(item['_id'])
                    elif 'id' in item:
                        original_id = str(item['id'])
                
                if not original_id:
                    original_id = f'cat_{i}'
                
                # Crear registro CloudKit
                record = {
                    'recordName': self.generate_record_id('Category'),
                    'recordType': 'Category',
                    'fields': {},
                    'recordChangeTag': str(uuid.uuid4())
                }
                
                # Guardar mapeo
                self.category_id_map[original_id] = record['recordName']
                print(f"   📍 Mapeo categoría: {original_id} -> {record['recordName']}")
                
                # Mapear campos
                field_mapping = {
                    'name': 'name',
                    'color': 'color',
                    'icon': 'icon',
                    'order': 'order',
                    'type': 'type',
                    'userId': 'userId',
                    'monthlyBudget': 'monthlyBudget'
                }
                
                for firestore_field, cloudkit_field in field_mapping.items():
                    if firestore_field in item:
                        value = item[firestore_field]
                        if value is not None:
                            record['fields'][cloudkit_field] = self.create_field(value)
                
                transformed.append(record)
                
            except Exception as e:
                print(f"   ⚠️  Error transformando categoría {i}: {e}")
                continue
        
        # Guardar archivo
        output_file = os.path.join(self.output_dir, 'categories_cloudkit.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(transformed, f, indent=2, ensure_ascii=False)
        
        print(f"   ✅ Categorías transformadas: {len(transformed)}")
        return transformed
    
    def transform_transactions(self, data):
        """Transforma transacciones a formato CloudKit"""
        print("   🛠️  Transformando transacciones...")
        
        transformed = []
        success_count = 0
        
        for i, item in enumerate(data):
            try:
                # Crear registro CloudKit
                record = {
                    'recordName': self.generate_record_id('Transaction'),
                    'recordType': 'Transaction',
                    'fields': {},
                    'recordChangeTag': str(uuid.uuid4())
                }
                
                # Procesar campos simples
                simple_fields = ['amount', 'description', 'notes', 'type', 'userId']
                for field in simple_fields:
                    if field in item:
                        value = item[field]
                        if value is not None:
                            record['fields'][field] = self.create_field(value)
                
                # Procesar campos de fecha (SON MILISEGUNDOS desde época Unix)
                date_fields = ['date', 'createdAt', 'updatedAt']
                for date_field in date_fields:
                    if date_field in item:
                        value = item[date_field]
                        if value is not None:
                            # Convertir milisegundos a timestamp ISO
                            timestamp_str = self.convert_milliseconds_to_iso(value)
                            record['fields'][date_field] = {
                                'type': 'TIMESTAMP',
                                'value': timestamp_str
                            }
                
                # Procesar categoryId
                if 'categoryId' in item:
                    category_value = str(item['categoryId'])
                    if category_value in self.category_id_map:
                        record['fields']['categoryId'] = {
                            'type': 'REFERENCE',
                            'value': self.category_id_map[category_value]
                        }
                    else:
                        # Si no está mapeado, usar referencia genérica
                        record['fields']['categoryId'] = {
                            'type': 'REFERENCE',
                            'value': f'record::{category_value}'
                        }
                
                transformed.append(record)
                success_count += 1
                
                if (i + 1) % 50 == 0:
                    print(f"   🔄 Procesadas {i + 1}/{len(data)} transacciones")
                
            except Exception as e:
                print(f"   ⚠️  Error en transacción {i}: {e}")
                continue
        
        # Guardar archivo
        output_file = os.path.join(self.output_dir, 'transactions_cloudkit.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(transformed, f, indent=2, ensure_ascii=False)
        
        # Estadísticas
        with_category = sum(1 for t in transformed if 'categoryId' in t.get('fields', {}))
        
        print(f"   ✅ Transacciones transformadas: {success_count} de {len(data)}")
        print(f"   📍 Con categoryId: {with_category}/{success_count}")
        
        return transformed
    
    def transform_user_settings(self, data):
        """Transforma configuración de usuario a formato CloudKit"""
        print("   🛠️  Transformando configuración de usuario...")
        
        transformed = []
        
        for i, item in enumerate(data):
            try:
                # Crear registro CloudKit
                record = {
                    'recordName': self.generate_record_id('UserSettings'),
                    'recordType': 'UserSettings',
                    'fields': {},
                    'recordChangeTag': str(uuid.uuid4())
                }
                
                # Procesar todos los campos
                for key, value in item.items():
                    if value is not None and not key.startswith('_'):
                        record['fields'][key] = self.create_field(value)
                
                transformed.append(record)
                
            except Exception as e:
                print(f"   ⚠️  Error transformando userSettings {i}: {e}")
                continue
        
        # Guardar archivo
        output_file = os.path.join(self.output_dir, 'userSettings_cloudkit.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(transformed, f, indent=2, ensure_ascii=False)
        
        print(f"   ✅ Configuración transformada: {len(transformed)}")
        return transformed
    
    def convert_milliseconds_to_iso(self, milliseconds):
        """Convierte milisegundos desde época Unix a formato ISO para CloudKit"""
        try:
            # Convertir a segundos (float)
            seconds = milliseconds / 1000.0
            
            # Crear datetime object
            dt = datetime.fromtimestamp(seconds)
            
            # Formatear a ISO 8601 con timezone
            iso_str = dt.isoformat()
            
            # Agregar timezone si no tiene
            if '+' not in iso_str and 'Z' not in iso_str:
                iso_str += '+00:00'
            elif 'Z' in iso_str:
                iso_str = iso_str.replace('Z', '+00:00')
            
            return iso_str
            
        except Exception as e:
            print(f"   ⚠️  Error convirtiendo timestamp {milliseconds}: {e}")
            # En caso de error, usar fecha actual
            return datetime.now().isoformat() + '+00:00'
    
    def create_field(self, value):
        """Crea un campo en formato CloudKit (determina tipo automáticamente)"""
        if isinstance(value, bool):
            return {'type': 'INT64', 'value': 1 if value else 0}
        elif isinstance(value, int):
            # Verificar si podría ser un timestamp (números grandes)
            if value > 1000000000000:  # Mayor a 1 billón (probable timestamp)
                return {'type': 'INT64', 'value': value}
            else:
                return {'type': 'INT64', 'value': value}
        elif isinstance(value, float):
            return {'type': 'DOUBLE', 'value': value}
        else:
            return {'type': 'STRING', 'value': str(value)}
    
    def generate_record_id(self, record_type):
        """Genera un ID único para CloudKit"""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_id = str(uuid.uuid4())[:8]
        return f"{record_type.lower()}_{timestamp}_{random_id}"
    
    def show_summary(self):
        """Muestra un resumen de los archivos generados"""
        print("\n📋 Archivos generados:")
        print("-" * 40)
        
        for filename in sorted(os.listdir(self.output_dir)):
            if filename.endswith('.json'):
                filepath = os.path.join(self.output_dir, filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    print(f"📄 {filename}: {len(data)} registros")
                    
                    if filename == 'transactions_cloudkit.json' and data:
                        with_category = sum(1 for t in data if 'categoryId' in t.get('fields', {}))
                        print(f"   📍 Con categoryId: {with_category}")
                        
                        # Mostrar ejemplo de fecha convertida
                        if len(data) > 0:
                            sample = data[0]
                            if 'date' in sample.get('fields', {}):
                                date_value = sample['fields']['date']['value']
                                print(f"   📅 Ejemplo de fecha: {date_value}")
                        
                except Exception as e:
                    print(f"📄 {filename}: Error al leer - {e}")
    
    def create_import_instructions(self):
        """Crea instrucciones para importar a CloudKit"""
        instructions = """# Instrucciones para importar a CloudKit

## 🚀 Pasos para importar:

### 1. Preparar CloudKit Schema
En CloudKit Dashboard, crear estos Record Types:

#### Category
- name: String (Required)
- color: String  
- icon: String
- order: Int64
- type: String
- userId: String
- monthlyBudget: Double

#### Transaction
- amount: Double (Required)
- date: Timestamp (Required)
- description: String (Required)
- categoryId: Reference (to Category)
- type: String
- userId: String
- createdAt: Timestamp
- updatedAt: Timestamp

#### UserSettings
- userId: String (Required)
- (otros campos según el archivo)

### 2. Importar en ORDEN:
1. `categories_cloudkit.json`
2. `userSettings_cloudkit.json`  
3. `transactions_cloudkit.json`

### 3. Verificaciones:
✅ Todas las transacciones tienen categoryId  
✅ Los timestamps están en formato ISO 8601  
✅ Las referencias apuntan a categorías existentes  

## 📅 Nota sobre fechas:
Las fechas originales estaban en milisegundos desde época Unix (1 enero 1970).
Ejemplo: 1759265005668 ms = 25 octubre 2025 ~08:43:25 UTC
"""
        
        instructions_file = os.path.join(self.output_dir, 'IMPORT_INSTRUCTIONS.md')
        with open(instructions_file, 'w', encoding='utf-8') as f:
            f.write(instructions)
        
        print(f"\n📋 Instrucciones guardadas en: {instructions_file}")


if __name__ == "__main__":
    print("🚀 INICIANDO TRANSFORMACIÓN DE FIRESTORE A CLOUDKIT")
    print("=" * 60)
    
    # Directorio de exportación
    export_dir = "firestore_export_20260121_103852"
    
    # Verificar si existe
    if not os.path.exists(export_dir):
        print(f"❌ Error: No se encuentra '{export_dir}'")
        exit(1)
    
    # Crear transformador
    try:
        transformer = CloudKitTransformer(export_dir)
        transformer.transform_all_data()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()