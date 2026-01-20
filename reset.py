import os
import sqlite3

print("🔄 Resetting database...")

# Delete database files
db_files = ['courses.db', 'instance/courses.db']
for db_file in db_files:
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"🗑️ Deleted {db_file}")

print("✅ Database reset complete! Run: python app.py")