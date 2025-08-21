# --- frontend.py ---
import streamlit as st
import pandas as pd
from datetime import date
from backend import (
    create_tables, get_user_by_email, add_user, add_workout,
    get_user_workouts, get_workout_details, delete_workout,
    get_all_users, add_friend, get_friends, get_leaderboard_data
)

st.set_page_config(layout="wide", page_title="Fitness Tracker")

# Initialize the database tables on app startup
create_tables()

# --- User Session Management ---
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'exercises' not in st.session_state:
    # Initialize a list to hold exercise data
    st.session_state.exercises = []

if st.session_state.user_id is None:
    st.title("💪 Welcome to Your Fitness Tracker!")
    st.markdown("Please log in with your email or create a new account.")
    
    email = st.text_input("Enter your email:")
    
    if st.button("Log In"):
        user = get_user_by_email(email)
        if user:
            st.session_state.user_id = user[0]
            st.session_state.user_name = user[1]
            st.success(f"Welcome back, {st.session_state.user_name}!")
            st.experimental_rerun()
        else:
            st.warning("Email not found. Please create an account.")

    with st.form(key='create_account_form'):
        st.subheader("Create New Account")
        new_name = st.text_input("Name")
        new_email = st.text_input("Email")
        new_weight = st.number_input("Weight (kg)", min_value=1.0, format="%.2f")
        create_button = st.form_submit_button("Create Account")

        if create_button:
            if new_name and new_email and new_weight:
                user_id = add_user(new_name, new_email, new_weight)
                if user_id:
                    st.success("Account created successfully. Please log in.")
                else:
                    st.error("Failed to create account. Email may already be in use.")
            else:
                st.error("Please fill in all fields to create an account.")
else:
    # --- Main Application Interface (after login) ---
    st.sidebar.title(f"Hello, {st.session_state.user_name}!")
    if st.sidebar.button("Log Out"):
        st.session_state.user_id = None
        st.experimental_rerun()

    tab1, tab2, tab3, tab4 = st.tabs(["Dashboard", "Log Workout", "Leaderboard", "Friends & Goals"])

    # --- Dashboard Tab ---
    with tab1:
        st.header("My Dashboard")
        workouts_df = get_user_workouts(st.session_state.user_id)
        
        if not workouts_df.empty:
            st.subheader("Workout History")
            st.dataframe(workouts_df, use_container_width=True)
            
            # Allow user to view details or delete a workout
            st.markdown("---")
            st.subheader("Workout Details & Deletion")
            workout_ids = workouts_df['workout_id'].tolist()
            selected_workout_id = st.selectbox("Select a workout to view details or delete:", workout_ids, key='dashboard_select_workout')

            if selected_workout_id:
                details_df = get_workout_details(selected_workout_id)
                st.write("Exercises for selected workout:")
                st.dataframe(details_df, use_container_width=True)

                if st.button("Delete Selected Workout", key='delete_workout_btn'):
                    response = delete_workout(selected_workout_id)
                    st.success(response)
                    st.experimental_rerun()
        else:
            st.info("You haven't logged any workouts yet. Go to the 'Log Workout' tab to get started!")

    # --- Log Workout Tab ---
    with tab2:
        st.header("Log a New Workout")
        
        # Use a single form for the entire workout submission
        with st.form(key='add_workout_form'):
            workout_date = st.date_input("Date", value=date.today())
            duration_minutes = st.number_input("Duration (minutes)", min_value=1, value=30)
            notes = st.text_area("Notes")

            st.subheader("Add Exercises")
            
            # This loop displays the exercise input fields based on the session state list
            for i in range(len(st.session_state.exercises)):
                st.markdown(f"**Exercise {i+1}**")
                cols = st.columns(4)
                with cols[0]:
                    st.text_input("Exercise Name", value=st.session_state.exercises[i]['name'], key=f"ex_name_{i}")
                with cols[1]:
                    st.number_input("Sets", min_value=1, value=st.session_state.exercises[i]['sets'], key=f"ex_sets_{i}")
                with cols[2]:
                    st.number_input("Reps", min_value=1, value=st.session_state.exercises[i]['reps'], key=f"ex_reps_{i}")
                with cols[3]:
                    st.number_input("Weight (kg)", min_value=0.0, format="%.2f", value=st.session_state.exercises[i]['weight'], key=f"ex_weight_{i}")
            
            # Form submission buttons
            col_add, col_save = st.columns(2)
            
            with col_add:
                add_exercise_button = st.form_submit_button("Add Another Exercise")
                if add_exercise_button:
                    # Append a new exercise to the session state and rerun
                    st.session_state.exercises.append({'name': '', 'sets': 1, 'reps': 1, 'weight': 0.0})
                    st.experimental_rerun()
            
            with col_save:
                save_workout_button = st.form_submit_button("Save Workout")
                
                if save_workout_button:
                    # Collect all data from the form using session state keys
                    final_exercise_list = []
                    for i in range(len(st.session_state.exercises)):
                        exercise_name = st.session_state[f"ex_name_{i}"]
                        if exercise_name: # Only save exercises with a name
                            final_exercise_list.append({
                                'name': exercise_name,
                                'sets': st.session_state[f"ex_sets_{i}"],
                                'reps': st.session_state[f"ex_reps_{i}"],
                                'weight': st.session_state[f"ex_weight_{i}"]
                            })

                    if not final_exercise_list:
                        st.error("Please add at least one exercise with a name.")
                    else:
                        response = add_workout(st.session_state.user_id, workout_date, duration_minutes, notes, final_exercise_list)
                        st.success(response)
                        st.session_state.exercises = [] # Clear exercises after saving
                        st.experimental_rerun()

    # --- Leaderboard Tab ---
    with tab3:
        st.header("Leaderboard: Last 7 Days")
        st.info("Ranking based on total workout minutes in the last 7 days.")
        
        leaderboard_df = get_leaderboard_data(st.session_state.user_id)
        if not leaderboard_df.empty:
            st.dataframe(leaderboard_df, use_container_width=True)
        else:
            st.warning("No workout data available for you or your friends in the last 7 days.")

    # --- Friends & Goals Tab ---
    with tab4:
        st.header("Friends & Goals")
        
        st.subheader("Manage Friends")
        all_users_df = get_all_users()
        current_friends_df = get_friends(st.session_state.user_id)
        
        if not all_users_df.empty:
            non_friends = all_users_df[
                (~all_users_df['user_id'].isin(current_friends_df['user_id'])) & 
                (all_users_df['user_id'] != st.session_state.user_id)
            ]
            
            if not non_friends.empty:
                friend_options = {row['name']: row['user_id'] for _, row in non_friends.iterrows()}
                friend_to_add = st.selectbox("Add a new friend:", list(friend_options.keys()))
                
                if st.button("Add Friend"):
                    friend_id_to_add = friend_options[friend_to_add]
                    response = add_friend(st.session_state.user_id, friend_id_to_add)
                    st.info(response)
                    st.experimental_rerun()
            else:
                st.info("You are already friends with all other users.")

        st.markdown("---")
        st.subheader("Your Current Friends")
        if not current_friends_df.empty:
            st.dataframe(current_friends_df, use_container_width=True)
        else:
            st.info("You don't have any friends yet.")
            
        st.markdown("---")
        st.subheader("Set a New Goal")
        # Goal setting form will be implemented here
