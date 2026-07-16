import os
from dotenv import load_dotenv
load_dotenv()

import anthropic
from pypdf import PdfReader
import chromadb
from chromadb.utils import embedding_functions

from eval_dataset import mini_dataset

client = anthropic.Anthropic()

funcion_embeddings = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

chroma_client = chromadb.PersistentClient(path="./chroma_db")

# Conexión a la colección existente. NO se borra nada acá —
# esto se ejecuta también cuando app.py importa este archivo,
# y no queremos vaciar la base de datos cada vez que se abre el chat.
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


def buscar_chunks_relevantes(pregunta: str, k: int = 5, umbral_distancia: float = 1.5) -> list[str]:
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


def buscar_chunks_raw(pregunta: str, k: int = 5) -> list[str]:
    """Recuperación pura, sin el filtro de relevancia (para medir la calidad real de la búsqueda)."""
    resultados = coleccion.query(query_texts=[pregunta], n_results=k)
    return resultados["documents"][0]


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


def calcular_recall_at_k(dataset: list[dict], k: int = 5) -> float:
    """Mide qué porcentaje de preguntas encontraron su palabra clave entre los k chunks recuperados."""
    aciertos = 0
    for caso in dataset:
        chunks = buscar_chunks_raw(caso["pregunta"], k=k)
        encontrado = any(caso["palabra_clave"].lower() in chunk.lower() for chunk in chunks)
        if encontrado:
            aciertos += 1
            print(f"✅ '{caso['pregunta'][:50]}...' -> encontró '{caso['palabra_clave']}'")
        else:
            print(f"❌ '{caso['pregunta'][:50]}...' -> NO encontró '{caso['palabra_clave']}'")

    recall = aciertos / len(dataset)
    return recall


if __name__ == "__main__":
    # Reindexar desde cero SOLO cuando corremos main.py directamente.
    # Esto nunca se ejecuta cuando app.py importa este archivo,
    # así la base de datos no se borra cada vez que se abre el chat.
    try:
        chroma_client.delete_collection(name="documentos")
    except Exception:
        pass

    coleccion = chroma_client.get_or_create_collection(
        name="documentos",
        embedding_function=funcion_embeddings,
    )

    texto = cargar_pdf("docs/el_patito_feo_andersen.pdf")
    chunks = trocear_texto(texto)
    print(f"El documento se dividió en {len(chunks)} chunks")

    guardar_chunks(chunks, nombre_documento="patito_feo")
    print(f"Se guardaron {len(chunks)} chunks en Chroma\n")

    print("--- Medición de Recall ---")
    recall = calcular_recall_at_k(mini_dataset, k=5)
    print(f"\nRecall@5: {recall:.2f}\n")

    print("--- Prueba de conversación ---")
    pregunta = "¿Qué le pasó al patito feo con los otros animales de la granja?"
    respuesta = responder_pregunta(pregunta)
    print(f"\nPregunta: {pregunta}")
    print(f"Respuesta: {respuesta}")

    pregunta_sin_relacion = "¿Cuál es la capital de Francia?"
    respuesta2 = responder_pregunta(pregunta_sin_relacion)
    print(f"\nPregunta: {pregunta_sin_relacion}")
    print(f"Respuesta: {respuesta2}")