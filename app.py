import streamlit as st
from main import responder_pregunta, buscar_chunks_relevantes, calcular_recall_at_k
from eval_dataset import mini_dataset

st.set_page_config(
    page_title="Chat RAG - El Patito Feo",
    page_icon="📖",
    layout="centered",
)

# --- Estilos simples para darle un toque más prolijo ---
st.markdown("""
    <style>
    .stChatMessage { border-radius: 12px; }
    .metric-box { background-color: #1a212c; padding: 12px; border-radius: 8px; }
    </style>
""", unsafe_allow_html=True)

# --- Sidebar con información del proyecto ---
with st.sidebar:
    st.header("📊 Sobre este proyecto")
    st.markdown("""
    **RAG simple sobre un documento propio**

    - **LLM:** Claude Sonnet 5
    - **Embeddings:** paraphrase-multilingual-MiniLM-L12-v2
    - **Base vectorial:** ChromaDB (local)
    - **Documento indexado:** *El Patito Feo* (Andersen)
    """)

    st.divider()
    st.subheader("🎯 Métrica de calidad")
    st.metric(label="Recall", value="0.71")
    st.caption("Medido sobre un mini dataset de 7 preguntas con respuesta conocida.")

    st.divider()
    st.subheader("💡 Probá preguntando")
    ejemplos = [
        "¿Cómo era el clima al principio del cuento?",
        "¿Qué le dijeron los gansos silvestres al patito?",
        "¿Cuál es la capital de Francia?",
    ]
    for ejemplo in ejemplos:
        st.code(ejemplo, language=None)

# --- Estado de la conversación ---
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

# --- Título principal ---
st.title("📖 Chat RAG — El Patito Feo")
st.caption("Preguntá lo que quieras sobre el cuento. El sistema busca en el texto real antes de responder.")

# --- Mostrar historial de la conversación ---
for mensaje in st.session_state.mensajes:
    with st.chat_message(mensaje["role"]):
        st.write(mensaje["content"])
        if mensaje["role"] == "assistant" and "fuentes" in mensaje:
            with st.expander("📄 Ver fragmentos usados para esta respuesta"):
                for i, fuente in enumerate(mensaje["fuentes"], 1):
                    st.text(f"Fragmento {i}:\n{fuente[:300]}...")


# --- Input del chat ---
pregunta = st.chat_input("Escribí tu pregunta sobre el cuento...")

if pregunta:
    # Mostrar el mensaje del usuario
    st.session_state.mensajes.append({"role": "user", "content": pregunta})
    with st.chat_message("user"):
        st.write(pregunta)

    # Generar y mostrar la respuesta
    with st.chat_message("assistant"):
        with st.spinner("Buscando en el documento..."):
            fuentes = buscar_chunks_relevantes(pregunta)
            respuesta = responder_pregunta(pregunta)
        st.write(respuesta)
        if fuentes:
            with st.expander("📄 Ver fragmentos usados para esta respuesta"):
                for i, fuente in enumerate(fuentes, 1):
                    st.text(f"Fragmento {i}:\n{fuente[:300]}...")

    st.session_state.mensajes.append({
        "role": "assistant",
        "content": respuesta,
        "fuentes": fuentes,
    })

    