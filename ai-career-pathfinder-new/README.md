# AI Career Pathfinder

An intelligent career guidance platform that uses AI and machine learning to provide personalized job recommendations, resume analysis, and career development insights.

## Features

- **Smart Profile Building**: Comprehensive skill tracking with IT and non-IT categories
- **AI Job Recommendations**: Personalized job matching using advanced algorithms
- **Resume Analysis**: AI-powered resume parsing and improvement suggestions
- **Skill Gap Analysis**: Identifies missing skills and provides upskilling recommendations
- **Real-time Job Data**: Integration with LinkedIn, Indeed, and Coursera APIs
- **User Authentication**: Secure login and registration system

## Technology Stack

- **Backend**: Flask (Python)
- **Database**: MySQL
- **AI/ML**: Scikit-learn (Decision Tree, Cosine Similarity)
- **NLP**: spaCy for resume parsing
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **APIs**: LinkedIn Talent API, Indeed API, Coursera API

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai-career-pathfinder-new
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # source venv/bin/activate  # On macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install spaCy English model**
   ```bash
   python -m spacy download en_core_web_sm
   ```

5. **Set up MySQL database**
   - Install MySQL Server
   - Create a database named `career_pathfinder`
   - Update database credentials in `app.py`

6. **Configure environment variables**
   Create a `.env` file in the root directory:
   ```
   SECRET_KEY=your-secret-key-here
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your-mysql-password
   DB_NAME=career_pathfinder
   ```

## Running the Application

1. **Start the Flask application**
   ```bash
   python app.py
   ```

2. **Access the application**
   Open your browser and navigate to `http://localhost:5000`

## Usage

### Getting Started
1. **Register**: Create a new account with username, email, and password
2. **Login**: Sign in to access the dashboard
3. **Build Profile**: Add your IT and non-IT skills with proficiency levels
4. **Get Recommendations**: View personalized job recommendations
5. **Analyze Resume**: Upload your resume for AI-powered analysis

### Features Overview

#### Profile Management
- Select from comprehensive lists of IT and non-IT skills
- Set proficiency levels (Beginner, Intermediate, Advanced)
- Save and update your profile anytime

#### Job Recommendations
- AI-powered matching based on your skills
- Match percentage scoring
- Salary range insights
- Experience level filtering

#### Resume Analysis
- Upload PDF resumes for analysis
- Skill extraction and identification
- Experience level assessment
- Missing skills recommendations
- Upskilling course suggestions

## API Integration

The application is designed to integrate with:
- **LinkedIn Talent API**: For job postings and professional data
- **Indeed API**: For additional job opportunities
- **Coursera API**: For course recommendations and upskilling

*Note: API keys need to be configured for full functionality*

## Database Schema

### Users Table
- `id`: Primary key
- `username`: Unique username
- `email`: User email
- `password_hash`: Hashed password
- `created_at`: Registration timestamp

### User Skills Table
- `id`: Primary key
- `user_id`: Foreign key to users
- `skill_name`: Name of the skill
- `skill_type`: IT or Non-IT
- `proficiency_level`: Beginner/Intermediate/Advanced

### Resumes Table
- `id`: Primary key
- `user_id`: Foreign key to users
- `filename`: Original filename
- `parsed_text`: Extracted text content
- `analysis_result`: JSON analysis results
- `uploaded_at`: Upload timestamp

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Create a Pull Request

## Security Considerations

- Passwords are hashed using Werkzeug's security utilities
- File uploads are validated and secured
- SQL injection prevention through parameterized queries
- Session management for user authentication

## Future Enhancements

- Real-time chat support
- Advanced analytics dashboard
- Mobile application
- Integration with more job platforms
- AI-powered interview preparation
- Career path visualization
- Salary negotiation insights

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support, email support@aicareerpathfinder.com or create an issue in the repository.

## Acknowledgments

- spaCy for natural language processing
- Scikit-learn for machine learning algorithms
- Bootstrap for responsive UI components
- Flask community for the excellent web framework
