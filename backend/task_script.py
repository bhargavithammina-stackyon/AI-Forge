import asyncio
import traceback
import sys
import os

# Add the current directory to sys.path to ensure modules can be imported
sys.path.append(os.getcwd())

async def run():
    try:
        from app.db.session import SessionLocal
        from app.models.auth import User
        from app.models.sql_connection import SQLConnection
        from app.services.sql_assistant import sql_assistant_service
        
        db = SessionLocal()
        try:
            # 2) queries the current user's profile id from the auth DB by email
            user = db.query(User).filter(User.email == 'bhargavi.thammina@stackyon.com').first()
            if not user:
                print("User not found")
                return
            
            user_id = user.id
            print(f"User ID: {user_id}")

            # 3) lists SQL connections for that user
            connections = db.query(SQLConnection).filter(SQLConnection.user_id == user_id).all()
            if not connections:
                print("No SQL connections found for this user")
                return
            
            connection_id = connections[0].id
            print(f"Using Connection ID: {connection_id}")

            # 4) calls sql_assistant_service.ask_question
            result = await sql_assistant_service.ask_question(
                user_id=user_id,
                connection_id=connection_id,
                question='Count chat threads by user_id',
                max_rows=10
            )
            print("Result:")
            print(result)

        finally:
            db.close()
            
    except Exception:
        # 5) prints the full exception/traceback if it fails.
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(run())
