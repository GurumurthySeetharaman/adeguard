# ADEGuard 🛡️

AI-powered Adverse Drug Event (ADE) Detection System analyzing VAERS free-text symptom descriptions.

Built for **CureviaAI Hackathon**.

## Features

- **NER Analysis** - Extract adverse events and drugs using SciSpacy
- **Severity Classification** - Classify reports as Mild/Moderate/Severe
- **Clustering Visualization** - PCA + KMeans clustering of symptom embeddings
- **LIME Explainability** - Understand why predictions were made
- **Batch Processing** - Upload CSV files for bulk analysis
- **Dark Mode** - Full dark theme support

## Tech Stack

### Backend
- FastAPI + Python
- SciSpacy (en_core_sci_sm)
- Sentence-Transformers (all-MiniLM-L6-v2)
- LIME for explainability
- SQLite + FAISS

### Frontend
- React 18 + TypeScript
- Vite
- Tailwind CSS v4
- Recharts
- TanStack React Query

## Quick Start

### Backend
```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Access
Open http://localhost:5173

## Data

This project uses VAERS (Vaccine Adverse Event Reporting System) data.
Download from: https://vaers.hhs.gov/data/datasets.html

Place CSV files in the `data/` folder.

## Screenshots

*Add screenshots here*

## License

MIT