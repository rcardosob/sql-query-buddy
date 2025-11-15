# app.py
from dotenv import load_dotenv
import gradio as gr
load_dotenv()

import os
from src.main_agent import SQLBuddyAgent
from langchain_core.messages import HumanMessage, AIMessage



# --- 1. Inicialización y Gestión de Estado del Agente ---

# Inicializar el agente globalmente para mantener la memoria conversacional
# (Este paso ejecuta build_sql_buddy_graph() una vez al inicio)
try:
    AGENT = SQLBuddyAgent()
    INITIAL_HISTORY = AGENT.chat_history
    print("SQLBuddyAgent inicializado y listo para Gradio.")
except FileNotFoundError as e:
    print(f"ERROR CRÍTICO: Componentes de setup faltantes. {e}")
    # Usar un historial simple de error si el setup falló
    INITIAL_HISTORY = [AIMessage(content="ERROR: No se pudo inicializar el agente. Ejecute el setup (db_setup.py y rag_schema_setup.py) primero.")]
except Exception as e:
    print(f"ERROR INESPERADO al inicializar el agente: {e}")
    INITIAL_HISTORY = [AIMessage(content="ERROR: Falló la inicialización del agente por una excepción no esperada.")]

# --- 2. Función de Chat para Gradio ---

def respond(message, chat_history):
    """
    Función principal llamada por la interfaz de Gradio para procesar la pregunta del usuario.
    Para gr.ChatInterface, solo debe devolver el mensaje del asistente.
    """

    # (Opcional) puedes ignorar chat_history y confiar en AGENT.chat_history
    try:
        ai_response_structured = AGENT.invoke(message)
    except Exception as e:
        print(f"Error durante la invocación del agente: {e}")
        return f"ERROR: Fallo del Agente. Por favor, revisa la terminal. Detalle: {e}"

    # El AGENT ya actualizó su propio historial interno.
    # Tomamos el último mensaje de la IA desde ese historial.
    if AGENT.chat_history and isinstance(AGENT.chat_history[-1], AIMessage):
        return AGENT.chat_history[-1].content

    # Fallback por si por alguna razón no está en el historial:
    return str(ai_response_structured)


# --- 3. Definición de la Interfaz de Gradio ---

gr_chat_interface = gr.ChatInterface(
    fn=respond,
    chatbot=gr.Chatbot(
        height=500, 
        label="SQL Query Buddy - Data Analyst Agent",
        value=[(None, msg.content) for msg in INITIAL_HISTORY],
        type="tuples",   # explicito
    ),
    textbox=gr.Textbox(
        placeholder="Ej: 'Show me the total revenue per region for 2024.'",
        container=False, 
        scale=7
    ),
    type="tuples",  # mismo tipo que el chatbot
    title="SQL Query Buddy (LangGraph RAG Agent)",
    description="Convierte lenguaje natural en consultas SQL, las ejecuta y proporciona Insights impulsados por IA. Usa LangChain, Chroma y LangGraph.",
)


# --- 4. Ejecución del Servidor ---

if __name__ == "__main__":
    print("Iniciando servidor Gradio...")
    gr_chat_interface.launch(
        server_name="0.0.0.0", 
        server_port=7860,
        inbrowser=True) # Ejecución local