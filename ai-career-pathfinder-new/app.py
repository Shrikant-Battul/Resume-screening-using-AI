from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
import re

# Optional imports - will work without them for demo
try:
    import mysql.connector
    from mysql.connector import Error
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    print("MySQL not available - using in-memory storage for demo")

try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
    NLP_AVAILABLE = True
except (ImportError, OSError):
    NLP_AVAILABLE = False
    nlp = None
    print("spaCy not available - resume analysis will be limited")

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("PyPDF2 not available - PDF parsing will be limited")

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("Scikit-learn not available - using basic matching")

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    print("Requests not available - API integration limited")

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# In-memory storage for demo (replace with database in production)
users_db = {}
user_skills_db = {}
resumes_db = {}
user_counter = 1

# Database configuration (for when MySQL is available)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'password',  # Change this to your MySQL password
    'database': 'career_pathfinder'
}

def get_db_connection():
    """Get database connection"""
    if MYSQL_AVAILABLE:
        try:
            connection = mysql.connector.connect(**DB_CONFIG)
            return connection
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return None
    return None

def init_database():
    """Initialize database and create tables"""
    if MYSQL_AVAILABLE:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            
            # Create database if not exists
            cursor.execute("CREATE DATABASE IF NOT EXISTS career_pathfinder")
            cursor.execute("USE career_pathfinder")
            
            # Create users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create user_skills table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_skills (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT,
                    skill_name VARCHAR(100) NOT NULL,
                    skill_type ENUM('IT', 'Non-IT') NOT NULL,
                    proficiency_level ENUM('Beginner', 'Intermediate', 'Advanced') DEFAULT 'Beginner',
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            
            # Create resumes table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS resumes (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT,
                    filename VARCHAR(255) NOT NULL,
                    parsed_text TEXT,
                    analysis_result JSON,
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            
            connection.commit()
            cursor.close()
            connection.close()
            print("Database initialized successfully!")
    else:
        print("Using in-memory storage for demo")

# Sample skills data
IT_SKILLS = [
    'Python', 'Java', 'JavaScript', 'React', 'Angular', 'Vue.js', 'Node.js',
    'Django', 'Flask', 'Spring Boot', 'MySQL', 'PostgreSQL', 'MongoDB',
    'AWS', 'Azure', 'Docker', 'Kubernetes', 'Git', 'Linux', 'HTML/CSS',
    'Machine Learning', 'Data Science', 'AI', 'DevOps', 'Cybersecurity'
]

NON_IT_SKILLS = [
    'Project Management', 'Leadership', 'Communication', 'Marketing',
    'Sales', 'Finance', 'Accounting', 'HR', 'Customer Service',
    'Business Analysis', 'Content Writing', 'Graphic Design',
    'Digital Marketing', 'Social Media Management', 'Public Speaking'
]

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if MYSQL_AVAILABLE:
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                cursor.execute("SELECT id, username, password_hash FROM users WHERE username = %s", (username,))
                user = cursor.fetchone()
                cursor.close()
                connection.close()
                
                if user and check_password_hash(user[2], password):
                    session['user_id'] = user[0]
                    session['username'] = user[1]
                    flash('Login successful!', 'success')
                    return redirect(url_for('home'))
                else:
                    flash('Invalid username or password!', 'error')
        else:
            # In-memory storage for demo
            if username in users_db and check_password_hash(users_db[username]['password_hash'], password):
                session['user_id'] = users_db[username]['id']
                session['username'] = username
                flash('Login successful!', 'success')
                return redirect(url_for('home'))
            else:
                flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    global user_counter
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return render_template('register.html')
        
        password_hash = generate_password_hash(password)
        
        if MYSQL_AVAILABLE:
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                try:
                    cursor.execute(
                        "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                        (username, email, password_hash)
                    )
                    connection.commit()
                    flash('Registration successful! Please login.', 'success')
                    return redirect(url_for('login'))
                except mysql.connector.IntegrityError:
                    flash('Username or email already exists!', 'error')
                finally:
                    cursor.close()
                    connection.close()
        else:
            # In-memory storage for demo
            if username in users_db:
                flash('Username already exists!', 'error')
            else:
                users_db[username] = {
                    'id': user_counter,
                    'email': email,
                    'password_hash': password_hash
                }
                user_counter += 1
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('home.html', username=session['username'])

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/features')
def features():
    return render_template('features.html')

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    if request.method == 'POST':
        if MYSQL_AVAILABLE:
            # Clear existing skills
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                cursor.execute("DELETE FROM user_skills WHERE user_id = %s", (user_id,))
                
                # Add new skills
                it_skills = request.form.getlist('it_skills')
                non_it_skills = request.form.getlist('non_it_skills')
                
                for skill in it_skills:
                    proficiency = request.form.get(f'proficiency_{skill}', 'Beginner')
                    cursor.execute(
                        "INSERT INTO user_skills (user_id, skill_name, skill_type, proficiency_level) VALUES (%s, %s, %s, %s)",
                        (user_id, skill, 'IT', proficiency)
                    )
                
                for skill in non_it_skills:
                    proficiency = request.form.get(f'proficiency_{skill}', 'Beginner')
                    cursor.execute(
                        "INSERT INTO user_skills (user_id, skill_name, skill_type, proficiency_level) VALUES (%s, %s, %s, %s)",
                        (user_id, skill, 'Non-IT', proficiency)
                    )
                
                connection.commit()
                cursor.close()
                connection.close()
                flash('Profile updated successfully!', 'success')
        else:
            # In-memory storage for demo
            user_skills_db[user_id] = []
            
            # Add new skills
            it_skills = request.form.getlist('it_skills')
            non_it_skills = request.form.getlist('non_it_skills')
            
            for skill in it_skills:
                proficiency = request.form.get(f'proficiency_{skill}', 'Beginner')
                user_skills_db[user_id].append((skill, 'IT', proficiency))
            
            for skill in non_it_skills:
                proficiency = request.form.get(f'proficiency_{skill}', 'Beginner')
                user_skills_db[user_id].append((skill, 'Non-IT', proficiency))
            
            flash('Profile updated successfully!', 'success')
    
    # Get current user skills
    user_skills = []
    if MYSQL_AVAILABLE:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            cursor.execute("SELECT skill_name, skill_type, proficiency_level FROM user_skills WHERE user_id = %s", (user_id,))
            user_skills = cursor.fetchall()
            cursor.close()
            connection.close()
    else:
        # In-memory storage for demo
        user_skills = user_skills_db.get(user_id, [])
    
    return render_template('profile.html', 
                         it_skills=IT_SKILLS, 
                         non_it_skills=NON_IT_SKILLS, 
                         user_skills=user_skills)

@app.route('/job_recommendations')
def job_recommendations():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # Get user skills
    user_skills = []
    if MYSQL_AVAILABLE:
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            cursor.execute("SELECT skill_name FROM user_skills WHERE user_id = %s", (user_id,))
            user_skills = [skill[0] for skill in cursor.fetchall()]
            cursor.close()
            connection.close()
    else:
        # In-memory storage for demo
        user_skill_data = user_skills_db.get(user_id, [])
        user_skills = [skill[0] for skill in user_skill_data]
    
    # Generate job recommendations based on skills
    recommendations = generate_job_recommendations(user_skills)
    
    return render_template('job_recommendations.html', 
                         recommendations=recommendations, 
                         user_skills=user_skills)

@app.route('/analyze_resume', methods=['GET', 'POST'])
def analyze_resume():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        if 'resume' not in request.files:
            flash('No file selected!', 'error')
            return redirect(request.url)
        
        file = request.files['resume']
        if file.filename == '':
            flash('No file selected!', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Parse resume
            parsed_text = parse_resume(filepath)
            
            # Analyze resume
            analysis = analyze_resume_content(parsed_text)
            
            # Save to database
            connection = get_db_connection()
            if connection:
                cursor = connection.cursor()
                cursor.execute(
                    "INSERT INTO resumes (user_id, filename, parsed_text, analysis_result) VALUES (%s, %s, %s, %s)",
                    (session['user_id'], filename, parsed_text, json.dumps(analysis))
                )
                connection.commit()
                cursor.close()
                connection.close()
            
            # Clean up uploaded file
            os.remove(filepath)
            
            return render_template('resume_analysis.html', analysis=analysis)
    
    return render_template('analyze_resume.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'success')
    return redirect(url_for('index'))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ['pdf']

def parse_resume(filepath):
    """Parse PDF resume and extract text"""
    try:
        with open(filepath, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
        return text
    except Exception as e:
        print(f"Error parsing resume: {e}")
        return ""

def analyze_resume_content(text):
    """Analyze resume content and provide recommendations"""
    if not nlp:
        return {"error": "NLP model not available"}
    
    doc = nlp(text)
    
    # Extract skills mentioned in resume
    found_skills = []
    text_lower = text.lower()
    
    for skill in IT_SKILLS + NON_IT_SKILLS:
        if skill.lower() in text_lower:
            found_skills.append(skill)
    
    # Extract experience level
    experience_keywords = {
        'entry': ['intern', 'entry', 'junior', 'graduate', 'fresher'],
        'mid': ['2 years', '3 years', '4 years', 'mid', 'senior'],
        'senior': ['5+ years', 'lead', 'manager', 'director', 'senior']
    }
    
    experience_level = 'entry'
    for level, keywords in experience_keywords.items():
        if any(keyword in text_lower for keyword in keywords):
            experience_level = level
            break
    
    # Generate recommendations
    missing_skills = []
    if len(found_skills) < 5:
        for skill in IT_SKILLS[:10]:  # Suggest top IT skills
            if skill not in found_skills:
                missing_skills.append(skill)
    
    # Generate job recommendations
    job_recommendations = generate_job_recommendations(found_skills)
    
    return {
        'found_skills': found_skills,
        'experience_level': experience_level,
        'missing_skills': missing_skills[:5],  # Top 5 missing skills
        'job_recommendations': job_recommendations[:5],  # Top 5 job recommendations
        'upskill_suggestions': get_upskill_suggestions(missing_skills[:3])
    }

def generate_job_recommendations(user_skills):
    """Generate job recommendations based on user skills"""
    # Sample job data (in real implementation, this would come from APIs)
    job_database = [
        {
            'title': 'Python Developer',
            'company': 'Tech Corp',
            'location': 'Remote',
            'skills': ['Python', 'Django', 'MySQL', 'Git'],
            'experience': 'Mid-level',
            'salary': '$70,000 - $90,000'
        },
        {
            'title': 'Full Stack Developer',
            'company': 'StartupXYZ',
            'location': 'New York',
            'skills': ['JavaScript', 'React', 'Node.js', 'MongoDB'],
            'experience': 'Mid-level',
            'salary': '$80,000 - $100,000'
        },
        {
            'title': 'Data Scientist',
            'company': 'Data Analytics Inc',
            'location': 'San Francisco',
            'skills': ['Python', 'Machine Learning', 'Data Science'],
            'experience': 'Senior',
            'salary': '$100,000 - $130,000'
        },
        {
            'title': 'DevOps Engineer',
            'company': 'Cloud Solutions',
            'location': 'Remote',
            'skills': ['AWS', 'Docker', 'Kubernetes', 'Linux'],
            'experience': 'Mid-level',
            'salary': '$85,000 - $110,000'
        },
        {
            'title': 'Frontend Developer',
            'company': 'Design Studio',
            'location': 'Los Angeles',
            'skills': ['JavaScript', 'React', 'HTML/CSS', 'Vue.js'],
            'experience': 'Entry-level',
            'salary': '$60,000 - $80,000'
        }
    ]
    
    # Calculate similarity scores
    recommendations = []
    for job in job_database:
        skill_match = len(set(user_skills) & set(job['skills']))
        if skill_match > 0:
            similarity_score = skill_match / len(job['skills'])
            job['match_score'] = round(similarity_score * 100, 1)
            job['matching_skills'] = list(set(user_skills) & set(job['skills']))
            recommendations.append(job)
    
    # Sort by match score
    recommendations.sort(key=lambda x: x['match_score'], reverse=True)
    
    return recommendations

def get_upskill_suggestions(missing_skills):
    """Get upskilling course suggestions"""
    course_suggestions = []
    for skill in missing_skills:
        course_suggestions.append({
            'skill': skill,
            'course': f"Complete {skill} Course",
            'provider': 'Coursera',
            'duration': '4-6 weeks',
            'level': 'Beginner to Intermediate'
        })
    
    return course_suggestions

if __name__ == '__main__':
    init_database()
    app.run(debug=True)
