FROM python:3.14-slim

# Evita arquivos .pyc e buffering
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/order-service/src:/shared

# Diretório de trabalho
WORKDIR /order-service

# Instala dependências do sistema (útil para psycopg2, etc)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia apenas requirements primeiro (cache de build)
COPY order-service/requirements.txt .

# Instala dependências Python
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copia o restante do projeto
COPY order-service/ .
COPY shared/ /shared/shared/

# Porta da aplicação
EXPOSE 8080

# Comando padrão (FastAPI exemplo)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]