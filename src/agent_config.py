# src/agent_config.py

import os
from typing import TypedDict, List, Dict, Any
from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from .tools import execute_sql_query # Importamos la herramienta de ejecución
from langchain_core.documents import Document

# --- 1. CONFIGURACIÓN Y COMPONENTES BASE ---
CHROMA_PERSIST_DIR = "./chroma_db" 
CHROMA_COLLECTION_NAME = "sql_schema_collection"

# LLM: Usamos GPT-4o para mejor razonamiento de SQL e insights
LLM = ChatOpenAI(model="gpt-4o", temperature=0.1) 

# Inicialización del Retriever (Busca el esquema de la DB en Chroma)
def initialize_retriever():
    """Carga Chroma DB y retorna el retriever."""
    if not os.path.exists(CHROMA_PERSIST_DIR):
        raise FileNotFoundError(f"CRÍTICO: Chroma DB no encontrada en {CHROMA_PERSIST_DIR}. ¿Corriste rag_schema_setup.py?")
    
    embeddings = OpenAIEmbeddings() 
    vectorstore = Chroma(
        collection_name=CHROMA_COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_PERSIST_DIR
    )
    return vectorstore.as_retriever(k=4) 

SCHEMA_RETRIEVER = initialize_retriever()


# --- 2. DEFINICIÓN DEL ESTADO COMPARTIDO (LangGraph) ---
class AgentState(TypedDict):
    """
    Define el estado compartido que se pasa entre los nodos del Grafo.
    """
    user_query: str                  # Pregunta del usuario
    sql_query: str = ""              # SQL generado por el primer nodo
    db_results: str = ""             # Resultados de la ejecución SQL
    insight_narrative: str = ""      # Respuesta final (Explicación + Análisis)
    chat_history: List[BaseMessage]  # Historial conversacional para contexto


# --- 3. NODO: SQL_Generator ---
def sql_generator_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 1: Takes the question and history, retrieves the schema and generates the SQL query.
    """
    print("--- EJECUTANDO NODO 1: SQL GENERATOR ---")
    user_query = state["user_query"]
    
    # RAG: Recuperación de esquema (solo la query actual para buscar tablas relevantes)
    retrieved_schema_docs = SCHEMA_RETRIEVER.invoke(user_query)
    schema_context = "\n---\n".join([doc.page_content for doc in retrieved_schema_docs])
    
    # Prompt de Sistema CRÍTICO (enfocado en generar solo código SQL)
    system_prompt = f"""
    You are an expert SQL developer. Your sole task is to generate one SAFE SQL SELECT query 
    based on the user's question, the Chat History (for context), and the Database Schema.

    KEY INSTRUCTIONS:
    1. When filtering or extracting the year from a date column (like 'order_date'), you MUST use the SQLite function: 
    **strftime('%Y', date_column)**. Do NOT use YEAR() or DATE_PART().
    2. Review the Chat History to understand conversational context.
    3. Use **ONLY** the provided Database Schema to ensure accuracy.
    4. The output MUST be only the SQL query, with no markdown, no explanations, or extra text.

    DATABASE SCHEMA (Retrieved via RAG):
    ---------------------------------------------------
    {schema_context}
    ---------------------------------------------------
    """
    
    # Cadena de Generación de SQL
    sql_generation_chain = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("placeholder", "{chat_history}"), 
        ("human", "User query: {user_query}")
    ]) | LLM
    
    # Invocación y Limpieza del resultado
    result = sql_generation_chain.invoke({"chat_history": state["chat_history"], "user_query": user_query}).content.strip()

    if result.startswith("```"):
        sql_query = result.strip("```sql").strip("```").strip()
    else:
        sql_query = result
        
    print(f"SQL Generated: {sql_query}")
    return {"sql_query": sql_query}

# src/agent_config.py (Añadir al final del archivo)

# --- 4. NODO: SQL_Executor ---
def sql_executor_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 2: Executes the generated SQL query using the secure execution tool.
    """
    print("--- EJECUTANDO NODO 2: SQL EXECUTOR ---")
    sql_query = state["sql_query"]
    
    # Llamada a la herramienta definida en src/tools.py
    # La herramienta ya maneja la conexión, ejecución, formato (Pandas), y errores.
    db_execution_result = execute_sql_query.invoke(sql_query)
    
    print(f"DB Execution Result: {db_execution_result.splitlines()[0]}...")
    return {"db_results": db_execution_result}


# --- 5. NODO: Insight_Generator ---
def insight_generator_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 3: Interprets the DB results and generates the final structured response.
    """
    print("--- EJECUTANDO NODO 3: INSIGHT GENERATOR ---")

    # Contexto para el Prompt
    prompt_context = f"""
    You are a friendly and insightful Data Analyst. Your task is to generate a complete, 
    structured, and English response based on the following interaction and results.

    Original Question: {state["user_query"]}
    Executed SQL Query: {state["sql_query"]}
    Raw Database Results: {state["db_results"]}

    You must adhere to this STRICT FORMAT (project requirements):
    1. **SQL Explanation**: A brief, beginner-friendly description in English.
    2. **SQL Code**: The complete SQL query (use a markdown code block).
    3. **Results**: Copy the raw results table provided above (use a markdown code block).
    4. **Data Analysis (Insight)**: A key narrative in English that interprets the results, 
       highlighting patterns, trends, or anomalies relevant to the business.

    """

    insight_chain = ChatPromptTemplate.from_messages([
        ("system", "Generate the structured response in English following the specified format. Be concise and professional."),
        ("human", prompt_context)
    ]) | LLM

    insight_narrative = insight_chain.invoke({}).content
    
    print("Insight Generated.")
    return {"insight_narrative": insight_narrative}