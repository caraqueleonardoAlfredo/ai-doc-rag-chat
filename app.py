import streamlit as st
from main import responder_pregunta, cargar_pdf, trocear_texto, guardar_chunks, coleccion

st.title("Chat RAG sobre mis documentos")
st.write("Hacé una pregunta sobre el documento indexado (El Patito Feo).")

pregunta = st.text_input("Tu pregunta:")

if pregunta:
    with st.spinner("Buscando en los documentos..."):
        respuesta = responder_pregunta(pregunta)
    st.write("**Respuesta:**")
    st.write(respuesta)