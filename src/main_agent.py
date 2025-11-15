# src/main_agent.py

from typing import List, Any
from langchain_core.messages import HumanMessage, BaseMessage, AIMessage
from langgraph.graph import StateGraph, END
from .agent_config import (
    AgentState, 
    sql_generator_node, 
    sql_executor_node, 
    insight_generator_node
)

# ----------------------------------------------------
# 1. FUNCIÓN PRINCIPAL PARA CONSTRUIR EL GRAFO
# ----------------------------------------------------
def build_sql_buddy_graph():
    """Construye y compila el LangGraph para SQL Query Buddy (Flujo secuencial de 3 pasos)."""
    
    # 1. Inicializar el LangGraph con el estado definido en agent_config
    workflow = StateGraph(AgentState)
    
    # 2. Añadir los Nodos
    workflow.add_node("generate_sql", sql_generator_node)
    workflow.add_node("execute_sql", sql_executor_node)
    workflow.add_node("generate_insight", insight_generator_node)
    
    # 3. Definir las Aristas (Edges) - Flujo Secuencial
    # Entrada del agente al Generador SQL
    workflow.set_entry_point("generate_sql")
    
    # Generador SQL -> Ejecutor SQL
    workflow.add_edge("generate_sql", "execute_sql")
    
    # Ejecutor SQL -> Generador de Insight
    workflow.add_edge("execute_sql", "generate_insight")
    
    # Generador de Insight -> Fin del Grafo
    workflow.add_edge("generate_insight", END)
    
    # 4. Compilar el Grafo
    app = workflow.compile()
    
    print("--- LangGraph 'SQL Query Buddy' compilado exitosamente. ---")
    
    # 
    
    return app

# ----------------------------------------------------
# 2. CLASE WRAPPER PARA INTERACCIÓN CONVERSACIONAL (Memoria)
# ----------------------------------------------------
class SQLBuddyAgent:
    """Clase para manejar el estado conversacional y la ejecución del LangGraph."""
    
    def __init__(self):
        self.app = build_sql_buddy_graph()
        # Memoria: Inicializada con un mensaje de bienvenida (AIMessage)
        self.chat_history: List[BaseMessage] = [
            AIMessage(content="Hello! I am SQL Query Buddy, your conversational data analyst. Ask me anything about your retail data.")
        ]
        
    def invoke(self, user_query: str) -> str:
        """
        Ejecuta el grafo con la nueva pregunta del usuario y mantiene la memoria.
        Retorna la narrativa final del insight.
        """
        # 1. Preparar el estado inicial
        initial_state = {
            "user_query": user_query,
            # Pasamos todo el historial al estado inicial
            "chat_history": self.chat_history 
        }
        
        # 2. Ejecutar el grafo
        # El grafo procesará el estado y devolverá el estado final con el insight_narrative
        final_state = self.app.invoke(initial_state)
        
        # 3. Recuperar el resultado final
        final_narrative = final_state.get("insight_narrative", "Error: No se pudo generar la respuesta.")
        
        # 4. Actualizar la memoria conversacional para el siguiente turno
        # Agregamos la pregunta del usuario y la respuesta final del agente
        self.chat_history.append(HumanMessage(content=user_query))
        self.chat_history.append(AIMessage(content=final_narrative)) 
        
        # 5. Retornar solo el resultado final
        return final_narrative

# ----------------------------------------------------
# 3. BLOQUE DE PRUEBA (OPCIONAL)
# ----------------------------------------------------
if __name__ == "__main__":
    
    # --- PRUEBAS DE COHERENCIA Y MEMORIA ---
    try:
        print("\n--- INICIALIZANDO SQL QUERY BUDDY PARA PRUEBA DE VSCODE ---")
        agent = SQLBuddyAgent()
        
        # Test 1: Pregunta Inicial para establecer un contexto
        query1 = "Show the top 3 customers by total purchase amount."
        print(f"\n[HUMAN]: {query1}")
        response1 = agent.invoke(query1)
        print(f"\n[AI RESPONSE 1]:\n{response1}")
        
        # Test 2: Pregunta con Contexto (debería usar 'them' y el resultado anterior)
        query2 = "Now filter them to California only and show their sales this year."
        print(f"\n[HUMAN]: {query2}")
        response2 = agent.invoke(query2)
        print(f"\n[AI RESPONSE 2]:\n{response2}")
        
    except FileNotFoundError as e:
        print(f"\nFATAL ERROR: {e}")
        print("Por favor, revisa la configuración: Asegúrate de que hayas ejecutado 'python setup/db_setup.py' y 'python setup/rag_schema_setup.py' primero.")
    except Exception as e:
        print(f"\nERROR INESPERADO: {e}")
        # En caso de error, mostrar el historial para debug
        print(f"\nHistorial actual: {agent.chat_history if 'agent' in locals() else 'No disponible'}")