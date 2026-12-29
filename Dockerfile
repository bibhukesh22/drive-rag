FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m rag && mkdir data && chown rag data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api api
COPY processing processing
COPY connectors connectors
COPY embedding embedding
COPY search search
COPY samples samples
USER rag
EXPOSE 8000
CMD ["uvicorn","api.main:app","--host","0.0.0.0"]
