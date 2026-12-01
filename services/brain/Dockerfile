FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY michael_brain ./michael_brain
ENV PYTHONPATH=/app
EXPOSE 8100
CMD ["uvicorn", "michael_brain.server:app", "--host", "0.0.0.0", "--port", "8100"]
