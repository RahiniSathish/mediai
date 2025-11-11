# Scripts Directory

This directory contains utility scripts organized by category.

## Directory Structure

```
scripts/
├── setup/          # Setup and configuration scripts
├── data/           # Data management scripts
└── server/         # Server management scripts
```

## Setup Scripts (`setup/`)

- **setup.sh** - Initial project setup (creates venv, installs dependencies)
- **setup_env.py** - Creates .env file with API credentials

## Data Scripts (`data/`)

- **upload_data.py** - Upload and process CSV data files
- **reprocess_data.py** - Re-process data to generate embeddings

## Server Scripts (`server/`)

- **run_backend.py** - Start backend API server
- **start.sh** - Start Streamlit frontend
- **start_all.sh** - Start both backend and frontend together

## Usage

All scripts should be run from the project root directory:

```bash
# Setup
bash scripts/setup/setup.sh
python3 scripts/setup/setup_env.py

# Data management
python3 scripts/data/upload_data.py data/sample/sample_medical_inquiries_large.csv
python3 scripts/data/reprocess_data.py

# Server management
python3 scripts/server/run_backend.py
bash scripts/server/start_all.sh
```

