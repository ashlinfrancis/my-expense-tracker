from backend.database import engine, Base
from backend.models import User, GmailAccount, Message, Transaction

print("Creating database and tables...")
Base.metadata.create_all(bind=engine)
print("Database and tables created.")
