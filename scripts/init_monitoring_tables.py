"""Initialize monitoring schema tables in predictions database."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.db import get_engine, Base
from app.models import IngestionRun, DataQualityIssue, PredictionRun
from sqlalchemy import text

def main():
    engine = get_engine()
    
    # Create monitoring schema
    with engine.connect() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS monitoring"))
        conn.commit()
    
    # Create all tables
    Base.metadata.create_all(engine, checkfirst=True)
    print("✓ Monitoring tables created successfully")

if __name__ == "__main__":
    main()
