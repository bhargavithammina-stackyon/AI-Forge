import asyncio
import traceback
import sys
import os

# Add the current directory to sys.path to ensure modules can be imported
sys.path.append(os.getcwd())

async def run():
    try:
        from app.db.session import get_connection
        from app.services.sql_assistant_service import sql_assistant_service
        
        conn = await get_connection()
        try:
            # 2) queries the current user's profile id from the auth DB by email
            # Trying search in "user" table first.
            user_row = await conn.fetchrow("SELECT id FROM \"user\" WHERE email = ", 'bhargavi.thammina@stackyon.com')
            if not user_row:
                print("User not found")
                return
            
            user_id = user_row['id']
            print(f"User ID: {user_id}")

            # 3) lists SQL connections for that user
            connections = await conn.fetch("SELECT id FROM sql_connection WHERE user_id = ", user_id)
            if not connections:
                print("No SQL connections found for this user")
                return
            
            connection_id = connections[0]['id']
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
            await conn.close()
            
    except Exception:
        # 5) prints the full exception/traceback if it fails.
        traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(run())
