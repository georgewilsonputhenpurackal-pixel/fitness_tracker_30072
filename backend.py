# --- backend_fin.py ---
import psycopg2
import streamlit as st
import pandas as pd
from datetime import date, timedelta

# IMPORTANT: Replace these with your PostgreSQL connection details
DB_HOST = "localhost"
DB_NAME = "fitnesstracker_30072"
DB_USER = "postgres"
DB_PASSWORD = "Bangalore100%"

def get_connection():
    """Establishes and returns a connection to the PostgreSQL database."""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except psycopg2.Error as e:
        st.error(f"Error connecting to database: {e}")
        return None

def create_tables():
    """Creates all necessary tables if they don't already exist."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            # Create users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    weight NUMERIC(5, 2),
                    creation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create friends table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS friends (
                    user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
                    friend_id INT REFERENCES users(user_id) ON DELETE CASCADE,
                    PRIMARY KEY (user_id, friend_id),
                    CONSTRAINT different_users CHECK (user_id != friend_id)
                )
            """)

            # Create workouts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workouts (
                    workout_id SERIAL PRIMARY KEY,
                    user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
                    workout_date DATE NOT NULL,
                    duration_minutes INT NOT NULL,
                    notes TEXT
                )
            """)

            # Create exercises table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS exercises (
                    exercise_id SERIAL PRIMARY KEY,
                    workout_id INT REFERENCES workouts(workout_id) ON DELETE CASCADE,
                    exercise_name VARCHAR(100) NOT NULL,
                    sets INT,
                    reps INT,
                    weight NUMERIC(7, 2)
                )
            """)
            
            # Create goals table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS goals (
                    goal_id SERIAL PRIMARY KEY,
                    user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
                    goal_type VARCHAR(50) NOT NULL,
                    goal_value VARCHAR(255) NOT NULL,
                    start_date DATE NOT NULL,
                    end_date DATE,
                    is_completed BOOLEAN DEFAULT FALSE
                )
            """)
            conn.commit()
            return "All tables created successfully."
        except psycopg2.Error as e:
            st.error(f"Error creating tables: {e}")
        finally:
            cursor.close()
            conn.close()

# --- User Management CRUD ---

def add_user(name, email, weight):
    """Adds a new user to the database."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (name, email, weight) VALUES (%s, %s, %s) RETURNING user_id",
                (name, email, weight)
            )
            user_id = cursor.fetchone()[0]
            conn.commit()
            return user_id
        except psycopg2.Error as e:
            st.error(f"Error adding user: {e}")
        finally:
            cursor.close()
            conn.close()
    return None

def get_user_by_email(email):
    """Retrieves a user by their email address."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            return user
        except psycopg2.Error as e:
            st.error(f"Error fetching user: {e}")
            return None
        finally:
            cursor.close()
            conn.close()
            
def get_all_users():
    """Retrieves all users for the friends list."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT user_id, name FROM users ORDER BY name")
            users = cursor.fetchall()
            return pd.DataFrame(users, columns=['user_id', 'name'])
        except psycopg2.Error as e:
            st.error(f"Error fetching users: {e}")
            return pd.DataFrame()
        finally:
            cursor.close()
            conn.close()

# --- Workout Management CRUD ---

def add_workout(user_id, workout_date, duration_minutes, notes, exercises):
    """Adds a new workout and its associated exercises."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            # Insert the workout and get the new workout_id
            cursor.execute(
                "INSERT INTO workouts (user_id, workout_date, duration_minutes, notes) VALUES (%s, %s, %s, %s) RETURNING workout_id",
                (user_id, workout_date, duration_minutes, notes)
            )
            workout_id = cursor.fetchone()[0]

            # Insert all exercises for the new workout
            for exercise in exercises:
                cursor.execute(
                    "INSERT INTO exercises (workout_id, exercise_name, sets, reps, weight) VALUES (%s, %s, %s, %s, %s)",
                    (workout_id, exercise['name'], exercise['sets'], exercise['reps'], exercise['weight'])
                )
            
            conn.commit()
            return "Workout added successfully."
        except psycopg2.Error as e:
            st.error(f"Error adding workout: {e}")
            conn.rollback() # Rollback in case of error
        finally:
            cursor.close()
            conn.close()

def get_user_workouts(user_id):
    """Retrieves all workouts for a specific user."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM workouts WHERE user_id = %s ORDER BY workout_date DESC", (user_id,))
            workouts = cursor.fetchall()
            df_workouts = pd.DataFrame(workouts, columns=['workout_id', 'user_id', 'Date', 'Duration', 'Notes'])
            return df_workouts
        except psycopg2.Error as e:
            st.error(f"Error fetching workouts: {e}")
            return pd.DataFrame()
        finally:
            cursor.close()
            conn.close()

def get_workout_details(workout_id):
    """Retrieves exercises for a specific workout."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM exercises WHERE workout_id = %s", (workout_id,))
            exercises = cursor.fetchall()
            df_exercises = pd.DataFrame(exercises, columns=['exercise_id', 'workout_id', 'Exercise', 'Sets', 'Reps', 'Weight'])
            return df_exercises
        except psycopg2.Error as e:
            st.error(f"Error fetching workout details: {e}")
            return pd.DataFrame()
        finally:
            cursor.close()
            conn.close()
            
def delete_workout(workout_id):
    """Deletes a workout and all its exercises."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM workouts WHERE workout_id = %s", (workout_id,))
            conn.commit()
            return "Workout deleted successfully."
        except psycopg2.Error as e:
            st.error(f"Error deleting workout: {e}")
        finally:
            cursor.close()
            conn.close()
            
# --- Social and Leaderboard Functions ---

def add_friend(user_id, friend_id):
    """Adds a new friend connection."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO friends (user_id, friend_id) VALUES (%s, %s)",
                (user_id, friend_id)
            )
            conn.commit()
            return "Friend added successfully."
        except psycopg2.IntegrityError:
            return "Friendship already exists or invalid user ID."
        except psycopg2.Error as e:
            st.error(f"Error adding friend: {e}")
        finally:
            cursor.close()
            conn.close()
            
def get_friends(user_id):
    """Retrieves a list of a user's friends."""
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT u.user_id, u.name
                FROM friends f
                JOIN users u ON f.friend_id = u.user_id
                WHERE f.user_id = %s
            """, (user_id,))
            friends = cursor.fetchall()
            return pd.DataFrame(friends, columns=['user_id', 'name'])
        except psycopg2.Error as e:
            st.error(f"Error fetching friends: {e}")
            return pd.DataFrame()
        finally:
            cursor.close()
            conn.close()

def get_leaderboard_data(user_id):
    """
    Calculates and returns leaderboard data for a user and their friends.
    The metric is total workout minutes in the last 7 days.
    """
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        try:
            seven_days_ago = date.today() - timedelta(days=7)
            
            # Get the user's friends' IDs
            cursor.execute("SELECT friend_id FROM friends WHERE user_id = %s", (user_id,))
            friend_ids = [row[0] for row in cursor.fetchall()]
            
            # Add the current user's ID to the list
            all_ids = friend_ids + [user_id]
            
            # Get total workout minutes for each user in the list over the last 7 days
            cursor.execute(f"""
                SELECT u.name, SUM(w.duration_minutes) as total_minutes
                FROM users u
                JOIN workouts w ON u.user_id = w.user_id
                WHERE u.user_id = ANY(%s) AND w.workout_date >= %s
                GROUP BY u.name
                ORDER BY total_minutes DESC
            """, (all_ids, seven_days_ago))
            
            leaderboard = cursor.fetchall()
            df_leaderboard = pd.DataFrame(leaderboard, columns=['User', 'Total Minutes (Last 7 Days)'])
            return df_leaderboard
        except psycopg2.Error as e:
            st.error(f"Error fetching leaderboard: {e}")
            return pd.DataFrame()
        finally:
            cursor.close()
            conn.close()

