# src/tools.py

import sqlite3
import pandas as pd
from typing import Any, Dict, List
from langchain_core.tools import tool
import os

# Definimos la ruta de la base de datos plana, en la raíz del proyecto
# CRÍTICO: Debe ser la ruta donde se creó el archivo db_setup.py
DB_NAME = "retail_commerce.db" 

@tool
def execute_sql_query(sql_query: str) -> str:
    """
    Executes a read-only SQL query against the retail_commerce database and 
    returns the results as a human-readable string (Markdown table).

    Input must be a single, complete, valid SQL SELECT statement.
    Do not use INSERT, DELETE, or UPDATE statements.
    """
    # 1. Seguridad: Solo permitimos SELECT
    if not sql_query or not sql_query.strip().upper().startswith("SELECT"):
        return "ERROR: Only safe SELECT queries are allowed. Use a proper SELECT statement."

    conn = None
    if not os.path.exists(DB_NAME):
        return f"DATABASE ERROR: Database file '{DB_NAME}' not found. Did you run the setup script?"
        
    try:
        # 2. Conexión a la DB
        conn = sqlite3.connect(DB_NAME)
        
        # 3. Ejecución y formato con Pandas
        df = pd.read_sql_query(sql_query, conn)
        
        if df.empty:
            return "SUCCESS: Query executed successfully, but returned no rows."
        
        # 4. Formato de salida para el LLM
        markdown_table = df.to_markdown(index=False)
        
        return f"SUCCESS: Query executed. Results:\n{markdown_table}"
        
    except sqlite3.Error as e:
        # 5. Manejo de errores de sintaxis
        return f"DATABASE ERROR: The query failed to execute. Error details: {e}"
        
    finally:
        # 6. Cierre de conexión
        if conn:
            conn.close()