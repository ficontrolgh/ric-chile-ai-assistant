# RIC Chile AI Assistant

Asistente inteligente basado en RAG para consultar los Pliegos Técnicos
Normativos RIC de instalaciones eléctricas de Chile.

Proyecto desarrollado por **FICONTROL LAB** para el Challenge Alura Agente.

> Estado: prototipo funcional validado en Google Colab y publicado en GitHub.
> El despliegue definitivo en Oracle Cloud Infrastructure se encuentra pendiente.
**Repositorio público:** https://github.com/ficontrolgh/ric-chile-ai-assistant

## Descripción

RIC Chile AI Assistant permite formular preguntas en lenguaje natural
y recuperar información relacionada desde los documentos normativos RIC.

El sistema utiliza generación aumentada por recuperación, conocida como
RAG. Primero recupera fragmentos pertinentes desde un índice FAISS y
después Gemini redacta una respuesta basada exclusivamente en ese contexto.

## Objetivo

- Consultar los documentos RIC utilizando preguntas en español.
- Recuperar fragmentos mediante búsqueda semántica e híbrida.
- Generar respuestas sustentadas en la documentación recuperada.
- Rechazar consultas que no tengan respaldo en los documentos.
- Mostrar los fragmentos utilizados como contexto.

## Arquitectura

1. Pregunta del usuario.
2. Búsqueda semántica e híbrida.
3. Recuperación desde el índice vectorial FAISS.
4. Selección de fragmentos relevantes de los RIC.
5. Envío del contexto recuperado a Gemini.
6. Generación de una respuesta basada en los fragmentos.
7. Presentación mediante una interfaz Gradio.

## Preparación documental

1. Consolidación de los documentos RIC en un PDF.
2. Extracción del texto con PyPDF.
3. División del contenido en fragmentos.
4. Generación local de embeddings multilingües.
5. Creación y almacenamiento del índice FAISS.

## Tecnologías

- Python
- Google Colab
- Google Gemini API
- Gradio
- PyPDF
- LangChain
- Sentence Transformers
- FAISS
- Google Drive
- GitHub
- Oracle Cloud Infrastructure, pendiente

## Modelos

**Modelo generativo:** `gemini-3.5-flash`

**Modelo de embeddings:**
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`

Los embeddings se ejecutan localmente. La aplicación no utiliza
embeddings de Google.

## Estructura del repositorio

- `app.py`: aplicación principal.
- `requirements.txt`: dependencias.
- `.gitignore`: exclusiones de seguridad.
- `LICENSE`: licencia MIT.
- `README.md`: documentación.
- `faiss_index/`: índice vectorial.
- `notebook/`: notebook de prueba.
- `screenshots/`: evidencias visuales.

El PDF consolidado no se incluirá inicialmente en el repositorio debido
a su tamaño y a la necesidad de revisar su forma de distribución.

## Instalación

1. Clonar el repositorio.
2. Crear y activar un entorno virtual.
3. Ejecutar `pip install -r requirements.txt`.
4. Configurar la variable de entorno `GEMINI_API_KEY`.
5. Ejecutar `python app.py`.

La URL de clonación se agregará después de crear el repositorio público.

## API Key

La API Key debe guardarse en los secretos de Google Colab o como variable
de entorno con el nombre `GEMINI_API_KEY`.

La clave nunca debe escribirse dentro de `app.py` ni subirse a GitHub.

## Pregunta principal validada

**Pregunta:**

¿Qué resistencia mecánica mínima debe tener una caja de empalme?

**Resultado validado:**

- Resistencia mecánica mínima IK 09.
- Referencia al RIC N.º 01.
- Numeral 6.5.
- Referencia adicional al punto 6.1.20 del RIC N.º 02.
- Recomendación de revisar el documento oficial vigente.

## Prueba negativa

**Pregunta:**

¿Cuál es el precio actual de la electricidad en Santiago?

**Resultado esperado:**

No encontré información suficiente en los fragmentos recuperados de los RIC.

## Captura

![Captura](screenshots/ric_assistant_funcionando.png)

## Limitaciones

- El índice FAISS original no conserva metadatos de página en todos los fragmentos.
- Algunas fuentes pueden mostrar que la página PDF no está disponible.
- La respuesta depende de la calidad de los fragmentos recuperados.
- El enlace temporal de Gradio no es un despliegue permanente.
- El despliegue definitivo en OCI sigue pendiente.

## Advertencia

Este proyecto es educativo y experimental. Las respuestas son referenciales
y no constituyen asesoría profesional ni interpretación oficial.

Antes de tomar decisiones técnicas se deben revisar los documentos oficiales
vigentes publicados por la Superintendencia de Electricidad y Combustibles.

## Estado del Challenge Alura

- [x] Agente funcional.
- [x] Código fuente organizado.
- [x] Ejemplos de preguntas y respuestas.
- [x] Arquitectura documentada.
- [x] Captura funcional.
- [x] Repositorio público de GitHub.
- [x] Historial de commits.
- [ ] Despliegue permanente en OCI.
- [ ] URL y evidencia del despliegue.

## Autoría

Desarrollado por **FICONTROL LAB**.

Proyecto: **RIC Chile AI Assistant**

Año: **2026**

## Licencia

El código fuente se distribuye bajo la licencia MIT.

La licencia del código no implica propiedad sobre los documentos normativos
utilizados como fuente.
