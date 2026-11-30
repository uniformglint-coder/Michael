FROM python:3.12-slim
WORKDIR /app
COPY services/api/pyproject.toml ./pyproject.toml
COPY services/api/src ./src
RUN pip install --no-cache-dir .
EXPOSE 8000
CMD ["uvicorn", "michael_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
