# 1️⃣ Base Python image
FROM python:3.10

# 2️⃣ Working directory
WORKDIR /app

# 3️⃣ Install PostgreSQL client for pg_isready
RUN apt-get update && apt-get install -y postgresql-client

# 4️⃣ Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5️⃣ Copy full project into container
COPY . .

# 6️⃣ Make wait-for-postgres.sh executable
RUN chmod +x wait-for-postgres.sh

# 7️⃣ Expose port for FastAPI
EXPOSE 8000

# 8️⃣ Run backend and wait for Postgres
ENTRYPOINT ["./wait-for-postgres.sh", "postgres", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
