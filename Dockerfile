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

# Executa como usuário sem privilégios (não root)
RUN useradd --create-home --uid 10001 appuser
USER appuser

# Porta padrão local; plataformas cloud (Render/Railway/Koyeb) injetam a variável PORT
ENV PORT=8000
EXPOSE 8000

# Forma shell com exec: expande ${PORT} e mantém o uvicorn como PID 1 (recebe SIGTERM)
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
