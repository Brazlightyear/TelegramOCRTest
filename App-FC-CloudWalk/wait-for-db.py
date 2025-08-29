import os, time, psycopg2, sys

host = os.getenv("PG_HOST", "postgres")
port = int(os.getenv("PG_PORT", "5433"))
db   = os.getenv("PG_DB", "frauddb")
user = os.getenv("PG_USER", "frauduser")
pwd  = os.getenv("PG_PASSWORD", "fraudpass")

for i in range(60):
    try:
        psycopg2.connect(host=host, port=port, dbname=db, user=user, password=pwd).close()
        print("✅ Database is ready")
        sys.exit(0)
    except Exception as e:
        print("⏳ Waiting for DB...", e)
        time.sleep(2)

print("❌ Database not ready after 2 minutes")
sys.exit(1)
