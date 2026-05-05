$ErrorActionPreference = "Stop"

Write-Host "Starting VN30 crawler stack..."
docker compose up -d --build

Write-Host "Waiting for app container to become ready..."
Start-Sleep -Seconds 20

Write-Host "Initializing schema and storage..."
Write-Host "Checking database readiness..."
docker compose run --rm app python scripts/wait_db.py
docker compose run --rm app python main.py init

Write-Host "Collecting links from CafeF hidden API..."
docker compose run --rm app python main.py collect

Write-Host "Downloading article HTML to S3..."
docker compose run --rm app python main.py download --limit 500

Write-Host "Extracting article features..."
docker compose run --rm app python main.py extract --limit 500

Write-Host "Pipeline completed."
