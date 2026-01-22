#!/usr/bin/env python3
"""
Script de migración: Firestore → CloudKit
Extrae todos los datos y los prepara para CloudKit
"""

import json
import csv
import os
from datetime import datetime
from typing import Dict, List, Any
import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter
import hashlib

class FirestoreExporter:
    def __init__(self, service_account_path: str):
        """
        Inicializa el cliente de Firestore
        
        Args:
            service_account_path: Ruta al archivo JSON de credenciales
        """
        print("🚀 Inicializando Firestore Exporter...")
        
        # Cargar credenciales
        if not os.path.exists(service_account_path):
            raise FileNotFoundError(f"Archivo no encontrado: {service_account_path}")
            
        cred = credentials.Certificate(service_account_path)
        firebase_admin.initialize_app(cred)
        self.db = firestore.client()
        
        # Directorio para exportación
        self.export_dir = f"firestore_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.makedirs(self.export_dir, exist_ok=True)
        
        print(f"✅ Firestore inicializado. Exportando a: {self.export_dir}")
    
    def generate_user_id(self, original_id: str) -> str:
        """
        Genera un ID de usuario único para CloudKit
        Basado en el ID original de Firestore
        """
        # Hashear para mantener privacidad pero consistencia
        return hashlib.sha256(original_id.encode()).hexdigest()[:16]
    
    def export_collection(self, collection_name: str) -> List[Dict[str, Any]]:
        """
        Exporta todos los documentos de una colección
        
        Returns:
            Lista de documentos con metadatos
        """
        print(f"📦 Exportando colección: {collection_name}")
        
        try:
            # Obtener TODOS los documentos
            docs = self.db.collection(collection_name).stream()
            
            documents = []
            for doc in docs:
                doc_data = doc.to_dict()
                doc_data['_id'] = doc.id
                doc_data['_collection'] = collection_name
                doc_data['_exported_at'] = datetime.now().isoformat()
                
                documents.append(doc_data)
                
                # Progress
                if len(documents) % 100 == 0:
                    print(f"  📄 Documentos exportados: {len(documents)}")
            
            print(f"✅ {collection_name}: {len(documents)} documentos")
            return documents
            
        except Exception as e:
            print(f"❌ Error exportando {collection_name}: {e}")
            return []
    
    def export_all_collections(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Exporta todas las colecciones importantes
        """
        print("\n" + "="*60)
        print("🔥 EXPORTANDO TODAS LAS COLECCIONES")
        print("="*60)
        
        collections_to_export = [
            'categories',
            'transactions', 
            'user_settings',
            'budget_history'
        ]
        
        all_data = {}
        
        for collection in collections_to_export:
            data = self.export_collection(collection)
            all_data[collection] = data
            
            # Guardar inmediatamente como respaldo
            self.save_as_json(collection, data)
            self.save_as_csv(collection, data)
        
        return all_data
    
    def analyze_data_relationships(self, all_data: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """
        Analiza relaciones entre datos para planificar migración
        """
        print("\n" + "="*60)
        print("🔍 ANALIZANDO RELACIONES DE DATOS")
        print("="*60)
        
        analysis = {
            'total_documents': 0,
            'collections': {},
            'user_references': {},
            'data_quality': {}
        }
        
        # Analizar cada colección
        for collection_name, documents in all_data.items():
            analysis['total_documents'] += len(documents)
            
            # Estadísticas por colección
            analysis['collections'][collection_name] = {
                'count': len(documents),
                'sample_fields': list(documents[0].keys()) if documents else [],
                'date_range': self._get_date_range(documents),
                'user_ids': self._extract_user_ids(documents)
            }
            
            # Detectar referencias a usuarios
            user_refs = self._find_user_references(documents)
            if user_refs:
                analysis['user_references'][collection_name] = user_refs
        
        # Generar reporte
        self._generate_analysis_report(analysis)
        
        return analysis
    
    def _get_date_range(self, documents: List[Dict]) -> Dict[str, str]:
        """Encuentra el rango de fechas en los documentos"""
        dates = []
        for doc in documents:
            for key, value in doc.items():
                if isinstance(value, datetime):
                    dates.append(value)
                elif 'date' in key.lower() and isinstance(value, str):
                    try:
                        dates.append(datetime.fromisoformat(value.replace('Z', '+00:00')))
                    except:
                        pass
        
        if dates:
            return {
                'min': min(dates).isoformat(),
                'max': max(dates).isoformat()
            }
        return {'min': 'N/A', 'max': 'N/A'}
    
    def _extract_user_ids(self, documents: List[Dict]) -> List[str]:
        """Extrae IDs de usuario únicos"""
        user_ids = set()
        for doc in documents:
            # Buscar campos que puedan contener user IDs
            for key, value in doc.items():
                if 'user' in key.lower() or 'owner' in key.lower():
                    if isinstance(value, str) and value:
                        user_ids.add(value)
        
        return list(user_ids)[:10]  # Solo primeros 10 para reporte
    
    def _find_user_references(self, documents: List[Dict]) -> List[str]:
        """Encuentra referencias a usuarios en documentos"""
        references = []
        for doc in documents:
            doc_refs = []
            for key, value in doc.items():
                if any(ref in key.lower() for ref in ['userid', 'ownerid', 'createdby']):
                    doc_refs.append(f"{key}: {value}")
            
            if doc_refs:
                references.append({
                    'doc_id': doc.get('_id', 'N/A'),
                    'references': doc_refs
                })
        
        return references[:5]  # Solo primeros 5
    
    def save_as_json(self, collection_name: str, data: List[Dict[str, Any]]):
        """Guarda datos como JSON"""
        filename = os.path.join(self.export_dir, f"{collection_name}.json")
        
        # Convertir datetime a string para JSON
        def datetime_serializer(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Type {type(obj)} not serializable")
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=datetime_serializer, ensure_ascii=False)
        
        print(f"💾 JSON guardado: {filename}")
    
    def save_as_csv(self, collection_name: str, data: List[Dict[str, Any]]):
        """Guarda datos como CSV"""
        if not data:
            return
            
        filename = os.path.join(self.export_dir, f"{collection_name}.csv")
        
        # Obtener todos los campos únicos
        fieldnames = set()
        for doc in data:
            fieldnames.update(doc.keys())
        
        fieldnames = list(fieldnames)
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for doc in data:
                # Convertir datetime a string
                row = {}
                for key, value in doc.items():
                    if isinstance(value, datetime):
                        row[key] = value.isoformat()
                    else:
                        row[key] = str(value) if value is not None else ''
                
                writer.writerow(row)
        
        print(f"💾 CSV guardado: {filename}")
    
    def _generate_analysis_report(self, analysis: Dict[str, Any]):
        """Genera reporte de análisis"""
        report_file = os.path.join(self.export_dir, "ANALYSIS_REPORT.md")
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# 📊 Reporte de Análisis - Migración Firestore a CloudKit\n\n")
            f.write(f"**Fecha de exportación:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("## 📈 Resumen General\n")
            f.write(f"- **Total de documentos:** {analysis['total_documents']:,}\n")
            f.write(f"- **Colecciones exportadas:** {len(analysis['collections'])}\n\n")
            
            f.write("## 🗂️ Detalle por Colección\n")
            for collection, stats in analysis['collections'].items():
                f.write(f"### {collection}\n")
                f.write(f"- **Documentos:** {stats['count']:,}\n")
                f.write(f"- **Rango de fechas:** {stats['date_range']['min']} → {stats['date_range']['max']}\n")
                f.write(f"- **Campos de muestra:** {', '.join(stats['sample_fields'][:5])}\n")
                
                if stats['user_ids']:
                    f.write(f"- **IDs de usuario encontrados:** {len(stats['user_ids'])} muestras\n")
                
                f.write("\n")
            
            if analysis['user_references']:
                f.write("## 👥 Referencias a Usuarios\n")
                for collection, refs in analysis['user_references'].items():
                    f.write(f"### {collection}\n")
                    for ref in refs:
                        f.write(f"- **Documento {ref['doc_id']}:**\n")
                        for r in ref['references']:
                            f.write(f"  - {r}\n")
                    f.write("\n")
            
            f.write("## 📋 Pasos Siguientes para Migración\n")
            f.write("""
1. **Transformar IDs de usuario** para CloudKit
2. **Adaptar estructura de datos** a modelos CloudKit
3. **Crear scripts de importación** específicos para cada colección
4. **Validar relaciones** entre datos migrados
5. **Ejecutar migración en lotes** para evitar timeouts
            """)
        
        print(f"📋 Reporte generado: {report_file}")

def main():
    """Función principal"""
    print("="*60)
    print("🔥 MIGRACIÓN FIRESTORE → CLOUDKIT")
    print("="*60)
    
    # Configuración
    SERVICE_ACCOUNT = "serviceAccountKey.json"
    
    try:
        # 1. Inicializar exportador
        exporter = FirestoreExporter(SERVICE_ACCOUNT)
        
        # 2. Exportar todas las colecciones
        all_data = exporter.export_all_collections()
        
        # 3. Analizar datos
        analysis = exporter.analyze_data_relationships(all_data)
        
        # 4. Generar resumen
        print("\n" + "="*60)
        print("🎉 EXPORTACIÓN COMPLETADA")
        print("="*60)
        print(f"📁 Directorio de exportación: {exporter.export_dir}")
        print(f"📄 Total documentos: {analysis['total_documents']:,}")
        
        for collection, stats in analysis['collections'].items():
            print(f"  • {collection}: {stats['count']:,} documentos")
        
        print("\n📋 Siguientes pasos:")
        print("1. Revisar ANALYSIS_REPORT.md")
        print("2. Transformar datos para CloudKit")
        print("3. Importar a CloudKit usando los archivos JSON")
        
    except Exception as e:
        print(f"❌ Error durante la exportación: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()