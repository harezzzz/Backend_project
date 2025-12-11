# Organization Management Service

Backend service for managing organizations in a multi-tenant architecture using FastAPI and MongoDB.

## Features
- Create, Get, Update, Delete Organizations.
- Dynamic collection creation per organization.
- JWT-based Admin Authentication.
- Master Database for metadata.

## Setup

1. **Prerequisites**:
   - Python 3.8+
   - MongoDB installed and running locally on `mongodb://localhost:27017`

2. **Installation**:
   ```bash
   python -m venv venv
   # Windows
   .\venv\Scripts\activate
   # Linux/Mac
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```

3. **Configuration**:
   - The app uses default settings in `app/core/config.py`.
   - Set environment variables `MONGO_URL` or `SECRET_KEY` to override.

## Running the Application

```bash
uvicorn app.main:app --reload
```

Server will start at `http://localhost:8000`.
Swagger UI docs available at `http://localhost:8000/docs`.

## Testing

Run the provided test script:
```bash
python test_flow.py
```

## Architecture
See `design.md` for details on the architecture and trade-offs.
