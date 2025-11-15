# 🤖 SQL Query Buddy: Conversational Data Analyst Agent

## 🎯 Resumen del Proyecto

**SQL Query Buddy** es un agente de IA conversacional diseñado para permitir a los usuarios explorar y obtener *insights* de una base de datos utilizando **lenguaje natural**. El sistema convierte preguntas en código SQL seguro, lo ejecuta en tiempo real contra la base de datos, y luego utiliza un Large Language Model (LLM) para generar un análisis de datos y una explicación amigable sobre los resultados obtenidos.

El agente mantiene el **contexto conversacional** a lo largo de múltiples turnos (ej. "Ahora, solo filtra por California").

---

## 🛠️ Stack Tecnológico y Arquitectura

Este proyecto sigue un diseño modular de sistemas agénticos utilizando el patrón de Orquestación de Grafo para asegurar la fiabilidad y trazabilidad.

### Arquitectura de Agente (LangGraph)

El sistema opera como una **Cadena Secuencial de Múltiples Tareas** orquestada por **LangGraph**:

1.  **Nodo 1: `SQL_Generator`**
    * **Función:** Recibe la pregunta del usuario y el historial de chat.
    * **Mecanismo:** Utiliza **RAG (Retrieval Augmented Generation)** para recuperar el esquema de la base de datos relevante de ChromaDB y lo inyecta en el *prompt* del LLM para generar la consulta SQL.

2.  **Nodo 2: `SQL_Executor`**
    * **Función:** Recibe la consulta SQL.
    * **Mecanismo:** Utiliza una **Tool** (herramienta) segura para ejecutar la sentencia `SELECT` contra la base de datos SQLite y devuelve los resultados en formato Markdown (Pandas).

3.  **Nodo 3: `Insight_Generator`**
    * **Función:** Recibe la pregunta, el SQL y los resultados brutos.
    * **Mecanismo:** Utiliza un segundo *prompt* LLM para interpretar los datos y generar la respuesta final estructurada: **Explicación del SQL + Código SQL + Resultados Brutos + Análisis de Datos (Insight narrativo).**

### Tecnologías Clave

* **Framework de Agentes:** **LangGraph** (Orquestación, Estado, Nodos)
* **RAG/VectorDB:** **ChromaDB** (Indexación y Recuperación del Esquema de la Base de Datos)
* **LLM:** **OpenAI GPT-4o** (Razonamiento y Generación de SQL/Insights)
* **Base de Datos:** **SQLite** (Base de datos de Retail Commerce de ejemplo)
* **Frontend:** **Gradio** (Interfaz de chat interactiva)
* **Lenguaje:** Python

---

## 🚀 Instalación y Ejecución

Sigue estos pasos para configurar y ejecutar el proyecto en tu entorno VSCode.

### Prerequisitos

* [**Conda**](https://docs.conda.io/en/latest/) (o Mamba) instalado.
* **Clave de OpenAI** (`OPENAI_API_KEY`).

### Paso 1: Configurar el Entorno

Crea el archivo **`.env`** en la raíz del proyecto y añade tu clave:
```.env
OPENAI_API_KEY="sk-tu-clave-aqui"