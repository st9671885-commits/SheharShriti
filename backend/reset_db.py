"""
Deletes ALL SHEHARSHRITI data from MongoDB (reports, evidence, feedback,
oversight actions and the ID counters), so the next report becomes
SHR-2026-000001 again. Use it before a demo.

    cd backend
    python reset_db.py
"""
from app.database import db, init_database

init_database()

answer = input(
    f"This will DELETE every record in database '{db.name}'. Type YES to continue: "
)

if answer.strip() == "YES":
    for name in ["reports", "evidence", "feedback", "oversight_actions", "counters"]:
        db[name].delete_many({})
        print(f"cleared: {name}")
    print("Done. The next report will be SHR-2026-000001.")
else:
    print("Cancelled. Nothing was deleted.")
