import streamlit as st
import uuid
from pypdf import PdfReader
import chromadb
from chromadb.utils import embedding_functions
import anthropic
from dotenv import load_dotenv

load_dotenv()

MAX_PAGINAS = 30

def extraer_texto_respuesta(respuesta) -> str:
    """Extrae solo el texto final de la respuesta, ignorando bloques de 'thinking'."""
    for bloque in respuesta.content:
        if bloque.type == "text":
            return bloque.text
    return ""

client = anthropic.Anthropic()

funcion_embeddings = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

chroma_client = chromadb.PersistentClient(path="./chroma_db")


# --- Funciones de procesamiento (adaptadas para trabajar con archivos subidos) ---

def cargar_pdf_desde_bytes(archivo_subido) -> tuple[str, int]:
    """Lee un PDF subido por el usuario (no desde disco) y devuelve su texto + cantidad de páginas."""
    reader = PdfReader(archivo_subido)
    texto_completo = ""
    for pagina in reader.pages:
        texto_completo += pagina.extract_text() + "\n"
    return texto_completo, len(reader.pages)


def trocear_texto(texto: str, tamano_chunk: int = 500, overlap: int = 50) -> list[str]:
    chunks = []
    inicio = 0
    while inicio < len(texto):
        chunks.append(texto[inicio:inicio + tamano_chunk])
        inicio += tamano_chunk - overlap
    return chunks


def obtener_coleccion_sesion(session_id: str):
    """Cada sesión tiene su propia colección aislada, para que los documentos de distintos usuarios no se mezclen."""
    return chroma_client.get_or_create_collection(
        name=f"sesion_{session_id}",
        embedding_function=funcion_embeddings,
    )


def indexar_documento(coleccion, chunks: list[str]):
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    coleccion.upsert(documents=chunks, ids=ids)


def buscar_chunks_relevantes(coleccion, pregunta: str, k: int = 5, umbral_distancia: float = 1.5) -> list[str]:
    resultados = coleccion.query(query_texts=[pregunta], n_results=k)
    documentos = resultados["documents"][0]
    distancias = resultados["distances"][0]
    return [doc for doc, dist in zip(documentos, distancias) if dist < umbral_distancia]


def responder_pregunta(coleccion, pregunta: str) -> str:
    chunks_relevantes = buscar_chunks_relevantes(coleccion, pregunta)

    if not chunks_relevantes:
        return "No tengo información sobre eso en el documento que subiste. Probá con una pregunta relacionada al contenido."

    contexto = "\n\n---\n\n".join(chunks_relevantes)

    respuesta = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": f"""Respondé la pregunta basándote ÚNICAMENTE en el siguiente contexto.
Si el contexto no tiene información suficiente para responder, decí explícitamente que no lo sabés.

Contexto:
{contexto}

Pregunta: {pregunta}"""
        }],
    )
    return extraer_texto_respuesta(respuesta)


# --- Interfaz ---

st.set_page_config(page_title="Chat con tu PDF", page_icon="📄", layout="centered")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "documento_indexado" not in st.session_state:
    st.session_state.documento_indexado = False

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

with st.sidebar:
    st.header("📄 Tu documento")
    archivo = st.file_uploader("Subí un PDF (máx. 30 páginas)", type="pdf")

    if archivo is not None and not st.session_state.documento_indexado:
        with st.spinner("Procesando el documento..."):
            texto, num_paginas = cargar_pdf_desde_bytes(archivo)

            if num_paginas > MAX_PAGINAS:
                st.error(f"El PDF tiene {num_paginas} páginas. El límite para esta demo es {MAX_PAGINAS}.")
            else:
                chunks = trocear_texto(texto)
                coleccion = obtener_coleccion_sesion(st.session_state.session_id)
                indexar_documento(coleccion, chunks)
                st.session_state.documento_indexado = True
                st.session_state.nombre_archivo = archivo.name
                st.success(f"'{archivo.name}' indexado ({len(chunks)} fragmentos).")

    if st.session_state.documento_indexado:
        st.info(f"📄 Documento activo: **{st.session_state.get('nombre_archivo', 'documento')}**")
        if st.button("Subir otro documento"):
            st.session_state.documento_indexado = False
            st.session_state.mensajes = []
            st.rerun()

st.title("📄 Chat con tu PDF")
st.caption("Subí un documento y hacele preguntas — el sistema busca en el texto real antes de responder.")

if not st.session_state.documento_indexado:
    st.info("👈 Subí un PDF en la barra lateral para empezar.")
else:
    for mensaje in st.session_state.mensajes:
        with st.chat_message(mensaje["role"]):
            st.write(mensaje["content"])

    pregunta = st.chat_input("Escribí tu pregunta sobre el documento...")

    if pregunta:
        st.session_state.mensajes.append({"role": "user", "content": pregunta})
        with st.chat_message("user"):
            st.write(pregunta)

        with st.chat_message("assistant"):
            with st.spinner("Buscando en el documento..."):
                coleccion = obtener_coleccion_sesion(st.session_state.session_id)
                respuesta = responder_pregunta(coleccion, pregunta)
            st.write(respuesta)

        st.session_state.mensajes.append({"role": "assistant", "content": respuesta})