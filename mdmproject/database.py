import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

def get_db_connection(with_db=True):
    try:
        if with_db:
            return pymysql.connect(
                host=os.getenv("MYSQL_HOST", "localhost"),
                user=os.getenv("MYSQL_USER", "root"),
                password=os.getenv("MYSQL_PASSWORD", ""),
                database=os.getenv("MYSQL_DB", "complaint_management_system"),
                cursorclass=pymysql.cursors.DictCursor
            )
        else:
            return pymysql.connect(
                host=os.getenv("MYSQL_HOST", "localhost"),
                user=os.getenv("MYSQL_USER", "root"),
                password=os.getenv("MYSQL_PASSWORD", ""),
                cursorclass=pymysql.cursors.DictCursor
            )
    except pymysql.MySQLError as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def init_db():
    # Connect without specifying database to create it if it doesn't exist
    conn = get_db_connection(with_db=False)
    if not conn:
        print("Failed to initialize database (could not connect to MySQL).")
        return
        
    try:
        with conn.cursor() as cursor:
            db_name = os.getenv("MYSQL_DB", "complaint_management_system")
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        conn.commit()
    except Exception as e:
        print(f"Error creating db: {e}")
    finally:
        conn.close()

    # Reconnect with the database selected to create tables
    conn = get_db_connection()
    if not conn:
        return
        
    try:
        with conn.cursor() as cursor:
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    name VARCHAR(100),
                    email VARCHAR(150),
                    is_admin BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Migration safeguard: attempt to add columns gracefully if table already existed
            try:
                cursor.execute('ALTER TABLE users ADD COLUMN name VARCHAR(100)')
            except Exception:
                pass
            try:
                cursor.execute('ALTER TABLE users ADD COLUMN email VARCHAR(150)')
            except Exception:
                pass
            
            # Complaints table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS complaints (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    tracking_id VARCHAR(20) UNIQUE NOT NULL,
                    user_id INT,
                    title VARCHAR(150) NOT NULL,
                    description TEXT NOT NULL,
                    status ENUM('Pending', 'In Progress', 'Resolved', 'Rejected') DEFAULT 'Pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
                )
            ''')
        conn.commit()
        print("Database schemas initialized successfully.")
    except Exception as e:
        print(f"Error creating tables: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    init_db()
