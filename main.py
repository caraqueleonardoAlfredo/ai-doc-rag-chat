import os
from dotenv import load_dotenv
load_dotenv()

import anthropic
from pypdf import PdfReader
import chromadb
from chromadb.utils import embedding_functions

client = anthropic.Anthropic()

funcion_embeddings = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

chroma_client = chromadb.PersistentClient(path="./chroma_db")

coleccion = chroma_client.get_or_create_collection(
    name="documentos",
    embedding_function=funcion_embeddings,
)


def cargar_pdf(ruta_pdf: str) -> str:
    """Lee un PDF y devuelve todo su texto como un solo string."""
    reader = PdfReader(ruta_pdf)
    texto_completo = ""
    for pagina in reader.pages:
        texto_completo += pagina.extract_text() + "\n"
    return texto_completo


def trocear_texto(texto: str, tamano_chunk: int = 500, overlap: int = 50) -> list[str]:
    """Corta un texto largo en pedazos de tamaño similar, con superposición entre ellos."""
    chunks = []
    inicio = 0
    while inicio < len(texto):
        fin = inicio + tamano_chunk
        chunk = texto[inicio:fin]
        chunks.append(chunk)
        inicio += tamano_chunk - overlap
    return chunks


def guardar_chunks(chunks: list[str], nombre_documento: str):
    """Guarda (o actualiza) una lista de chunks en Chroma."""
    ids = [f"{nombre_documento}_chunk_{i}" for i in range(len(chunks))]
    coleccion.upsert(
        documents=chunks,
        ids=ids,
    )

def buscar_chunks_relevantes(pregunta: str, k: int = 3, umbral_distancia: float = 1.5) -> list[str]:
    """Busca los k chunks más parecidos a la pregunta. Descarta los que están muy lejos (poco relevantes)."""
    resultados = coleccion.query(
        query_texts=[pregunta],
        n_results=k,
    )
    documentos = resultados["documents"][0]
    distancias = resultados["distances"][0]

    chunks_relevantes = [
        doc for doc, dist in zip(documentos, distancias) if dist < umbral_distancia
    ]
    return chunks_relevantes


def responder_pregunta(pregunta: str) -> str:
    """RAG simple: busca contexto relevante y genera una respuesta basada en él."""
    chunks_relevantes = buscar_chunks_relevantes(pregunta)

    if not chunks_relevantes:
        return "No tengo información sobre eso en los documentos que indexé. Probá con una pregunta relacionada al contenido cargado."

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
    return respuesta.content[0].text


if __name__ == "__main__":
    texto = cargar_pdf("docs/el_patito_feo_andersen.pdf")
    chunks = trocear_texto(texto)
    print(f"El documento se dividió en {len(chunks)} chunks")

    guardar_chunks(chunks, nombre_documento="patito_feo")
    print(f"Se guardaron {len(chunks)} chunks en Chroma")

    pregunta = "¿Qué le pasó al patito feo con los otros animales de la granja?"
    respuesta = responder_pregunta(pregunta)
    print(f"\nPregunta: {pregunta}")
    print(f"Respuesta: {respuesta}")

    pregunta_sin_relacion = "¿Cuál es la capital de Francia?"
    respuesta2 = responder_pregunta(pregunta_sin_relacion)
    print(f"\nPregunta: {pregunta_sin_relacion}")
    print(f"Respuesta: {respuesta2}")