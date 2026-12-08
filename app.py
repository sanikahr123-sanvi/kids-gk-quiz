import streamlit as st
import sqlite3
import datetime
import random

# Configure app presentation to scale nicely on mobile screens and computers
st.set_page_config(page_title="Kids GK Daily Quiz", page_icon="🏆", layout="centered")

# --- SQLITE DATABASE MANAGER ---
def init_db():
    conn = sqlite3.connect('quiz_app.db')
    c = conn.cursor()
    
    # Track registered users
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY, 
                    signup_date TEXT)''')
                    
    # Track daily quiz scores and dates
    c.execute('''CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    date TEXT,
                    score INTEGER,
                    questions_answered INTEGER)''')
                    
    # Question pool storage
    c.execute('''CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT,
                    question TEXT,
                    option1 TEXT, option2 TEXT, option3 TEXT, option4 TEXT,
                    correct_option INTEGER,
                    clue TEXT)''')
    
    c.execute("SELECT COUNT(*) FROM questions")
    if c.fetchone()[0] == 0:
        # Seed questions across multiple categories
        seed_questions = [
            ("Science", "Which planet is known as the Red Planet?", "Earth", "Mars", "Jupiter", "Venus", 2, "Named after the Roman god of war."),
            ("Animals", "Which is the largest mammal in the world?", "Elephant", "Blue Whale", "Brown Bear", "Giraffe", 2, "It lives in the deep ocean."),
            ("Geography", "Which country is home to the Kangaroo?", "India", "South Africa", "Australia", "Canada", 3, "It is also known as the Land Down Under."),
            ("Space", "What is the hot glowing star at the center of our Solar System?", "The Moon", "The Sun", "Mars", "Sirius", 2, "It warms us up during the daytime!"),
            ("Math", "How many sides does a triangle have?", "4", "3", "5", "6", 2, "Tri means three!"),
            ("History", "Who was the first person to step on the Moon?", "Neil Armstrong", "Buzz Aldrin", "Yuri Gagarin", "Elon Musk", 1, "He said: 'One small step for man...'"),
            ("General Knowledge", "How many days are in a regular year?", "360", "364", "365", "366", 3, "It ends with a five."),
            ("Science", "What is the frozen form of water called?", "Steam", "Ice", "Cloud", "Rain", 2, "We put it in drinks to make them cold."),
            ("Animals", "Which animal is known as the King of the Jungle?", "Tiger", "Elephant", "Lion", "Leopard", 3, "It has a giant golden mane."),
            ("Geography", "Where is the famous Taj Mahal located?", "India", "Egypt", "China", "Italy", 1, "It is in the city of Agra."),
            ("General Knowledge", "How many colors are there in a rainbow?", "5", "6", "7", "8", 3, "Violet, Indigo, Blue, Green, Yellow, Orange, Red."),
            ("Math", "What is 5 multiplied by 4?", "9", "15", "20", "25", 3, "Count by fives four times.")
        ]
        c.executemany("INSERT INTO questions (category, question, option1, option2, option3, option4, correct_option, clue) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", seed_questions)
        
    conn.commit()
    conn.close()

init_db()

# --- RETRIEVE 10 DAILY QUESTIONS SEEDED BY DATE ---
def get_daily_set():
    conn = sqlite3.connect('quiz_app.db')
    c = conn.cursor()
    c.execute("SELECT * FROM questions")
    all_q = c.fetchall()
    conn.close()
    
    # Generate a seed using the day of the year so the 10 questions remain persistent for a whole day
    day_seed = datetime.date.today().toordinal()
    random.seed(day_seed)
    daily_q = random.sample(all_q, min(len(all_q), 10))
    random.seed()
    return daily_q

# --- USER REGISTRATION & SCORE PERSISTENCE ---
def log_user(username):
    conn = sqlite3.connect('quiz_app.db')
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (username, signup_date) VALUES (?, ?)", (username, datetime.date.today().isoformat()))
    conn.commit()
    conn.close()

def save_attempt(username, score, total):
    conn = sqlite3.connect('quiz_app.db')
    c = conn.cursor()
    c.execute("INSERT INTO scores (username, date, score, questions_answered) VALUES (?, ?, ?, ?)",
              (username, datetime.date.today().isoformat(), score, total))
    conn.commit()
    conn.close()

# --- USER INTERFACE ---
st.title("🏆 Kids Daily GK Quiz App")
st.write("Challenge yourself with 10 questions daily! Use up to 2 clues if you get stuck!")

tab_quiz, tab_leaderboard, tab_stats = st.tabs(["🎮 Daily Test", "🏅 Scoreboard", "📈 Analytics Dashboard"])

with tab_quiz:
    name = st.text_input("Type your name to start playing:", key="username_field").strip()
    if name:
        log_user(name)
        
        # Initialize session parameters for the session user
        if 'game_active' not in st.session_state or st.session_state.player != name:
            st.session_state.game_active = True
            st.session_state.player = name
            st.session_state.daily_questions = get_daily_set()
            st.session_state.idx = 0
            st.session_state.score = 0
            st.session_state.clues_remaining = 2
            st.session_state.completed = False
            st.session_state.show_clue = False
            
        if not st.session_state.completed:
            cur_idx = st.session_state.idx
            q_list = st.session_state.daily_questions
            
            if cur_idx < len(q_list):
                q_id, cat, q_text, o1, o2, o3, o4, ans, hint = q_list[cur_idx]
                
                st.info(f"**Category**: {cat} | Question {cur_idx + 1} of {len(q_list)}")
                st.subheader(q_text)
                
                options = [o1, o2, o3, o4]
                user_selection = st.radio("Choose one answer option:", options, key=f"ans_radio_{cur_idx}")
                
                col_hint, _ = st.columns([1, 1])
                with col_hint:
                    if st.session_state.clues_remaining > 0:
                        if st.button(f"💡 Need a Clue? ({st.session_state.clues_remaining} Left)", key=f"clue_btn_{cur_idx}"):
                            st.session_state.show_clue = True
                    else:
                        st.button("💡 No Clues Left", disabled=True)
                        
                if st.session_state.show_clue:
                    st.warning(f"Clue: {hint}")
                    
                if st.button("Lock Answer & Continue ➡️", key=f"lock_btn_{cur_idx}"):
                    selected_num = options.index(user_selection) + 1
                    if selected_num == ans:
                        st.session_state.score += 1
                        
                    # Deduct clue count if used
                    if st.session_state.show_clue:
                        st.session_state.clues_remaining -= 1
                        
                    st.session_state.idx += 1
                    st.session_state.show_clue = False
                    st.rerun()
            else:
                st.session_state.completed = True
                save_attempt(name, st.session_state.score, len(q_list))
                st.rerun()
        else:
            st.balloons()
            st.success(f"🎉 Congratulations, {name}! You have completed today's quiz!")
            st.metric(label="Final Score", value=f"{st.session_state.score} / {len(st.session_state.daily_questions)}")
            
            if st.button("Retake Quiz"):
                st.session_state.game_active = False
                st.session_state.completed = False
                st.rerun()
    else:
        st.warning("👋 Please enter your name to unlock today's challenge!")

with tab_leaderboard:
    st.header("🏅 Top Players Today")
    conn = sqlite3.connect('quiz_app.db')
    c = conn.cursor()
    c.execute("SELECT username, MAX(score), date FROM scores GROUP BY username ORDER BY MAX(score) DESC LIMIT 10")
    leaders = c.fetchall()
    conn.close()
    
    if leaders:
        for position, player in enumerate(leaders, 1):
            st.write(f"**Rank {position}**: {player[0]} — {player[1]}/10 points ({player[2]})")
    else:
        st.write("No scores recorded yet. Jump in and be the first!")

with tab_stats:
    st.header("📈 Application Metrics (Owner Panel)")
    conn = sqlite3.connect('quiz_app.db')
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) FROM users")
    total_players = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM scores")
    attempts = c.fetchone()[0]
    
    st.subheader("Quick Metrics")
    col_players, col_attempts = st.columns(2)
    col_players.metric("👥 Total Users Registered", total_players)
    col_attempts.metric("📝 Total Attempts Logs", attempts)
    
    st.subheader("Recent Gameplay Records")
    c.execute("SELECT username, date, score FROM scores ORDER BY id DESC LIMIT 10")
    records = c.fetchall()
    conn.close()
    
    if records:
        for rec in records:
            st.text(f"Player '{rec[0]}' played on {rec[1]} -> Score: {rec[2]}/10")
    else:
        st.write("No activity history is available yet.")
