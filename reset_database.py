from app import create_app, db

app = create_app()

print("⚠️ WARNING: This will permanently delete ALL data from the database!")
confirm = input("Are you sure you want to continue? (yes/no): ").strip().lower()

if confirm == "yes":
    with app.app_context():
        meta = db.metadata
        for table in reversed(meta.sorted_tables):
            print(f"Clearing table: {table}")
            db.session.execute(table.delete())
        db.session.commit()
    print("✅ All tables cleared successfully!")
else:
    print("❌ Operation cancelled. Database not modified.")
