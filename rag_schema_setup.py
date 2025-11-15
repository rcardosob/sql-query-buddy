# rag_schema_setup.py

import os
import shutil
from dotenv import load_dotenv

# Dependencias de LangChain
from langchain_community.utilities import SQLDatabase
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings 
from langchain_core.documents import Document

# --- 1. CONFIGURACIÓN ---
load_dotenv()

# Rutas planas, consistentes con db_setup.py
DB_NAME = "retail_commerce.db"
CHROMA_PERSIST_DIR = "./chroma_db" 
CHROMA_COLLECTION_NAME = "sql_schema_collection"

# Inicialización del modelo de embeddings (Requiere OPENAI_API_KEY en .env)
try:
    EMBEDDINGS_MODEL = OpenAIEmbeddings() 
except Exception as e:
    print(f"ERROR: Falló la inicialización de OpenAIEmbeddings. Asegura tu OPENAI_API_KEY. Detalle: {e}")
    EMBEDDINGS_MODEL = None


# --- 2. EXTRACCIÓN DEL ESQUEMA (CHUNKED POR TABLA) ---

def get_db_schema_documents(db_name: str) -> list[Document]:
    """
    Extrae el DDL (schema) para CADA tabla y formatea cada tabla 
    como un Documento LangChain individual (chunking semántico).
    """
    if not os.path.exists(db_name):
        print(f"Error: Base de datos '{db_name}' no encontrada. Ejecuta db_setup.py primero.")
        return []
        
    print(f"Conectando a la base de datos: {db_name}")
    
    try:
        # Inicializar SQLDatabase utility
        db = SQLDatabase.from_uri(f"sqlite:///{db_name}")
    except Exception as e:
        print(f"Error al conectar a DB: {e}")
        return []
    
    all_table_names = db.get_table_names()
    schema_documents = []
    
    # Itera sobre cada tabla para crear un Documento separado
    for table_name in all_table_names:
        table_ddl = db.get_table_info(table_names=[table_name])
        
        schema_document = Document(
            page_content=table_ddl,
            metadata={
                "source": "database_schema", 
                "db_name": db_name, 
                "table_name": table_name
            }
        )
        schema_documents.append(schema_document)

    print(f"Esquema extraído exitosamente. Creados {len(schema_documents)} documentos (uno por tabla).")
    return schema_documents


# --- 3. CONFIGURACIÓN E INDEXACIÓN DE CHROMA DB ---

def setup_vector_store():
    """
    Ingresa los documentos de esquema en ChromaDB y retorna el retriever.
    """
    if EMBEDDINGS_MODEL is None:
        return None
        
    # 1. Obtener los documentos del esquema
    schema_documents = get_db_schema_documents(DB_NAME)
    
    if not schema_documents:
        print("Saltando la configuración del Vector Store debido a la falta de esquema.")
        return None

    # 2. Limpieza: Borrar la carpeta de persistencia anterior de Chroma
    if os.path.exists(CHROMA_PERSIST_DIR):
        print(f"Borrando directorio de persistencia anterior: {CHROMA_PERSIST_DIR}")
        shutil.rmtree(CHROMA_PERSIST_DIR)

    print(f"Creando Chroma vector store collection: {CHROMA_COLLECTION_NAME}")
    
    # 3. Indexación y persistencia
    vectorstore = Chroma.from_documents(
        documents=schema_documents,
        embedding=EMBEDDINGS_MODEL,
        collection_name=CHROMA_COLLECTION_NAME,
        persist_directory=CHROMA_PERSIST_DIR # <-- La persistencia ocurre aquí.
    )
    
    print(f"ChromaDB vector store configurado y persistido en {CHROMA_PERSIST_DIR}")
    
    # 4. Retorna el retriever
    return vectorstore.as_retriever()

# --- 4. BLOQUE DE EJECUCIÓN ---

if __name__ == "__main__":
    if EMBEDDINGS_MODEL:
        setup_vector_store()
    else:
        print("ERROR: No se pudo inicializar el modelo de embeddings. La indexación falló.")