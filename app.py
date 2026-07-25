# -*- coding: utf-8 -*-
"""
RIC Chile AI Assistant - version limpia

Uso recomendado en Google Colab:
1. Instalar dependencias en una celda:
   !pip install -qU google-genai gradio pypdf langchain-community \
       langchain-text-splitters langchain-huggingface sentence-transformers faiss-cpu
2. Guardar la API key en Secretos de Colab con el nombre GEMINI_API_KEY.
3. Subir RIC_CHILE_CONSOLIDADO.pdf a /content o guardarlo en Google Drive.
4. Ejecutar este archivo por secciones o con: %run ric_chile_ai_assistant_limpio.py
"""

import os
import re
from pathlib import Path

import gradio as gr
from google import genai
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

# -----------------------------------------------------------------------------
# 1. CONFIGURACION
# -----------------------------------------------------------------------------

MODELO_GEMINI = "gemini-3.5-flash"
MODELO_EMBEDDINGS = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
K_SEMANTICO = 6

RUTA_DRIVE = Path("/content/drive/MyDrive/RIC_Chile_AI_Assistant")
RUTA_PDF_DRIVE = RUTA_DRIVE / "RIC_CHILE_CONSOLIDADO.pdf"
RUTA_PDF_TEMPORAL = Path("/content/RIC_CHILE_CONSOLIDADO.pdf")
RUTA_INDICE = RUTA_DRIVE / "faiss_index"


def obtener_api_key():
    """Obtiene la clave desde Secretos de Colab o variable de entorno."""
    clave = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    if not clave:
        try:
            from google.colab import userdata
            clave = userdata.get("GEMINI_API_KEY")
        except Exception:
            clave = None

    if not clave:
        raise RuntimeError(
            "No se encontro GEMINI_API_KEY. Guardala en Secretos de Colab "
            "o como variable de entorno."
        )

    return clave


def montar_drive_si_corresponde():
    """Monta Google Drive solo cuando el codigo se ejecuta en Colab."""
    try:
        from google.colab import drive
        if not Path("/content/drive/MyDrive").exists():
            drive.mount("/content/drive")
    except ImportError:
        pass


def localizar_pdf():
    """Busca el PDF primero en Drive y luego en el almacenamiento temporal."""
    if RUTA_PDF_DRIVE.exists():
        return RUTA_PDF_DRIVE
    if RUTA_PDF_TEMPORAL.exists():
        return RUTA_PDF_TEMPORAL
    raise FileNotFoundError(
        "No se encontro RIC_CHILE_CONSOLIDADO.pdf en Google Drive ni en /content."
    )


# -----------------------------------------------------------------------------
# 2. EMBEDDINGS Y BASE VECTORIAL
# -----------------------------------------------------------------------------

def crear_embeddings():
    return HuggingFaceEmbeddings(
        model_name=MODELO_EMBEDDINGS,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def extraer_y_fragmentar_pdf(ruta_pdf):
    """Extrae el texto del PDF y lo divide conservando el numero de pagina."""
    lector = PdfReader(str(ruta_pdf))
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )

    textos = []
    metadatos = []

    for numero_pagina, pagina in enumerate(lector.pages, start=1):
        texto = pagina.extract_text() or ""
        if not texto.strip():
            continue

        fragmentos_pagina = splitter.split_text(texto)
        for fragmento in fragmentos_pagina:
            textos.append(fragmento)
            metadatos.append({"pagina_pdf": numero_pagina})

    print(f"Paginas detectadas: {len(lector.pages)}")
    print(f"Fragmentos creados: {len(textos)}")
    return textos, metadatos


def cargar_o_crear_base(embeddings):
    """Carga FAISS desde Drive o lo crea desde el PDF si no existe."""
    archivo_faiss = RUTA_INDICE / "index.faiss"
    archivo_pkl = RUTA_INDICE / "index.pkl"

    if archivo_faiss.exists() and archivo_pkl.exists():
        print("Cargando base FAISS guardada...")
        return FAISS.load_local(
            str(RUTA_INDICE),
            embeddings,
            allow_dangerous_deserialization=True,
        )

    ruta_pdf = localizar_pdf()
    print(f"Creando base FAISS desde: {ruta_pdf}")
    textos, metadatos = extraer_y_fragmentar_pdf(ruta_pdf)

    base = FAISS.from_texts(
        texts=textos,
        embedding=embeddings,
        metadatas=metadatos,
    )

    RUTA_INDICE.mkdir(parents=True, exist_ok=True)
    base.save_local(str(RUTA_INDICE))
    print(f"Base FAISS guardada en: {RUTA_INDICE}")
    return base


# -----------------------------------------------------------------------------
# 3. RECUPERACION HIBRIDA
# -----------------------------------------------------------------------------

def palabras_clave(pregunta):
    """Extrae palabras utiles para complementar la busqueda semantica."""
    palabras_vacias = {
        "que", "como", "cual", "cuales", "donde", "debe", "deben", "segun",
        "para", "por", "una", "uno", "unos", "unas", "del", "las", "los",
        "ric", "define", "definicion", "termino", "tiene", "tener", "chile",
    }
    tokens = re.findall(r"[a-zA-ZáéíóúñÁÉÍÓÚÑ0-9]+", pregunta.lower())
    return [token for token in tokens if len(token) >= 5 and token not in palabras_vacias]


def recuperar_documentos(base, pregunta, k=K_SEMANTICO):
    """Combina busqueda semantica con coincidencias literales para definiciones."""
    semanticos = base.similarity_search(pregunta, k=k)
    seleccionados = []
    vistos = set()

    def agregar(documento):
        clave = documento.page_content.strip()
        if clave and clave not in vistos:
            seleccionados.append(documento)
            vistos.add(clave)

    for documento in semanticos:
        agregar(documento)

    claves = palabras_clave(pregunta)
    documentos_base = getattr(base.docstore, "_dict", {}).values()

    coincidencias = []
    for documento in documentos_base:
        contenido = documento.page_content.lower()
        puntaje = sum(1 for clave in claves if clave in contenido)
        if puntaje:
            coincidencias.append((puntaje, documento))

    coincidencias.sort(key=lambda elemento: elemento[0], reverse=True)
    for _, documento in coincidencias[:4]:
        agregar(documento)

    return seleccionados[:8]


# -----------------------------------------------------------------------------
# 4. RAG CON GEMINI
# -----------------------------------------------------------------------------

def crear_cliente_gemini():
    return genai.Client(api_key=obtener_api_key())


def consultar_ric(pregunta, base, cliente):
    documentos = recuperar_documentos(base, pregunta)

    bloques = []
    for numero, documento in enumerate(documentos, start=1):
        pagina = documento.metadata.get("pagina_pdf", "no disponible")
        bloques.append(
            f"FRAGMENTO {numero} | PAGINA PDF {pagina}:\n{documento.page_content}"
        )

    contexto = "\n\n".join(bloques)

    instrucciones = f"""
Eres un asistente especializado en los Pliegos Tecnicos Normativos RIC
para instalaciones electricas de Chile.

Responde exclusivamente con la informacion del CONTEXTO RECUPERADO.

REGLAS OBLIGATORIAS:
1. No inventes ni completes informacion con conocimiento externo.
2. Si el contexto no permite responder, indica exactamente:
   "No encontre informacion suficiente en los fragmentos recuperados de los RIC."
3. Entrega una respuesta clara, tecnica y breve.
4. Menciona RIC, numeral y pagina cuando sean visibles en el contexto.
5. No presentes la respuesta como asesoria profesional definitiva.
6. Finaliza recomendando revisar el documento oficial vigente de la SEC.

PREGUNTA:
{pregunta}

CONTEXTO RECUPERADO:
{contexto}
"""

    respuesta = cliente.models.generate_content(
        model=MODELO_GEMINI,
        contents=instrucciones,
    )
    return respuesta.text, documentos


# -----------------------------------------------------------------------------
# 5. INTERFAZ GRADIO
# -----------------------------------------------------------------------------

def crear_interfaz(base, cliente):
    def responder(pregunta):
        if not pregunta or not pregunta.strip():
            return "Escribe una pregunta para consultar los documentos RIC.", ""

        try:
            respuesta, documentos = consultar_ric(pregunta, base, cliente)
            fuentes = []
            for numero, documento in enumerate(documentos, start=1):
                pagina = documento.metadata.get("pagina_pdf", "no disponible")
                fuentes.append(
                    f"--- Fragmento {numero} | Pagina PDF {pagina} ---\n"
                    f"{documento.page_content}"
                )
            return respuesta, "\n\n".join(fuentes)
        except Exception as error:
            return f"Ocurrio un error al procesar la consulta: {error}", ""

    with gr.Blocks(title="RIC Chile AI Assistant") as aplicacion:
        gr.Markdown(
            """
# RIC Chile AI Assistant

Asistente inteligente para consultar los Pliegos Tecnicos Normativos RIC
de instalaciones electricas de Chile.

**Importante:** La informacion es referencial y no reemplaza la revision
de los documentos oficiales vigentes de la SEC.
"""
        )
        pregunta = gr.Textbox(
            label="Pregunta",
            placeholder=(
                "Ejemplo: ¿Que resistencia mecanica minima debe tener "
                "una caja de empalme?"
            ),
            lines=3,
        )
        boton = gr.Button("Consultar normativa", variant="primary")
        respuesta = gr.Markdown(label="Respuesta del asistente")
        fuentes = gr.Textbox(
            label="Fragmentos recuperados desde los RIC",
            lines=14,
            interactive=False,
        )
        boton.click(responder, pregunta, [respuesta, fuentes])
        pregunta.submit(responder, pregunta, [respuesta, fuentes])

    return aplicacion


# -----------------------------------------------------------------------------
# 6. EJECUCION
# -----------------------------------------------------------------------------

def main():
    montar_drive_si_corresponde()
    embeddings = crear_embeddings()
    base = cargar_o_crear_base(embeddings)
    cliente = crear_cliente_gemini()

    print("RIC Chile AI Assistant listo.")
    aplicacion = crear_interfaz(base, cliente)
    aplicacion.launch(share=True, debug=False)


if __name__ == "__main__":
    main()
