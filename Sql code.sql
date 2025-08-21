-- Table for user profiles
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    weight NUMERIC(5, 2), -- Weight in a unit like kg or lbs
    creation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table for friends connections
-- This is a many-to-many relationship, so it requires a separate join table.
-- The UNIQUE constraint on (user_id, friend_id) prevents duplicate friendships.
CREATE TABLE IF NOT EXISTS friends (
    user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
    friend_id INT REFERENCES users(user_id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, friend_id),
    CONSTRAINT different_users CHECK (user_id != friend_id)
);

-- Table for workout sessions
CREATE TABLE IF NOT EXISTS workouts (
    workout_id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
    workout_date DATE NOT NULL,
    duration_minutes INT NOT NULL,
    notes TEXT
);

-- Table for individual exercises within a workout
-- This links each exercise to a specific workout and contains the details like reps, sets, and weight.
CREATE TABLE IF NOT EXISTS exercises (
    exercise_id SERIAL PRIMARY KEY,
    workout_id INT REFERENCES workouts(workout_id) ON DELETE CASCADE,
    exercise_name VARCHAR(100) NOT NULL,
    sets INT,
    reps INT,
    weight NUMERIC(7, 2)
);

-- Table for user goals
CREATE TABLE IF NOT EXISTS goals (
    goal_id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
    goal_type VARCHAR(50) NOT NULL, -- e.g., "workout frequency", "weight loss"
    goal_value VARCHAR(255) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    is_completed BOOLEAN DEFAULT FALSE
);
