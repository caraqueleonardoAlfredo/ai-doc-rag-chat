FROM python:3.13-slim

WORKDIR /app

COPY requirements-docker.txt .

# Instalamos PyTorch en su versión CPU-only explícitamente (mucho más liviana, sin paquetes NVIDIA)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY . .

RUN python indexar.py

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]