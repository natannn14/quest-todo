# Imagem base oficial e enxuta do Python
FROM python:3.12-slim

# Evita geração de arquivos .pyc e garante logs em tempo real no terminal do Docker
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Diretório de trabalho dentro do container
WORKDIR /app

# Copia e instala dependências primeiro para aproveitar o cache de camadas do Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação para o container
COPY ./app ./app

# Expõe a porta padrão da API FastAPI
EXPOSE 8000

# Comando de inicialização com Uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
