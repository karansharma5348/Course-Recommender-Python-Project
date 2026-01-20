from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime

app = Flask(__name__)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///courses.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    experience_level = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    interests = db.relationship('Interest', secondary='user_interests', backref='users')

class Interest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

class UserInterests(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    interest_id = db.Column(db.Integer, db.ForeignKey('interest.id'))

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    platform = db.Column(db.String(100))
    difficulty = db.Column(db.String(50))
    url = db.Column(db.String(500))
    interests = db.relationship('Interest', secondary='course_interests', backref='courses')

class CourseInterests(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    interest_id = db.Column(db.Integer, db.ForeignKey('interest.id'))

# Initialize database
def init_db():
    with app.app_context():
        # Drop and create all tables
        db.drop_all()
        db.create_all()
        
        # Add sample interests
        interests_data = [
            'python', 'javascript', 'java', 'web-development', 
            'data-science', 'machine-learning', 'mobile-development',
            'databases', 'devops', 'cloud-computing'
        ]
        
        for interest_name in interests_data:
            if not Interest.query.filter_by(name=interest_name).first():
                interest = Interest(name=interest_name)
                db.session.add(interest)
        
        # Add sample courses
        courses_data = [
            {
                'title': 'Python for Beginners',
                'description': 'Learn Python programming from scratch',
                'platform': 'Coursera',
                'difficulty': 'beginner',
                'url': 'https://www.coursera.org/learn/python',
                'interests': ['python']
            },
            {
                'title': 'Web Development Bootcamp',
                'description': 'Full-stack web development course',
                'platform': 'Udemy',
                'difficulty': 'beginner',
                'url': 'https://www.udemy.com/web-development',
                'interests': ['javascript', 'web-development']
            },
            {
                'title': 'Data Science Fundamentals',
                'description': 'Introduction to data science and machine learning',
                'platform': 'edX',
                'difficulty': 'intermediate',
                'url': 'https://www.edx.org/data-science',
                'interests': ['python', 'data-science', 'machine-learning']
            },
            {
                'title': 'Java Programming Masterclass',
                'description': 'Complete Java development course',
                'platform': 'Udemy',
                'difficulty': 'beginner',
                'url': 'https://www.udemy.com/java-programming',
                'interests': ['java']
            },
            {
                'title': 'Advanced JavaScript Concepts',
                'description': 'Deep dive into modern JavaScript',
                'platform': 'Pluralsight',
                'difficulty': 'advanced',
                'url': 'https://www.pluralsight.com/javascript-advanced',
                'interests': ['javascript', 'web-development']
            },
            {
                'title': 'Machine Learning A-Z',
                'description': 'Hands-on machine learning course',
                'platform': 'Udemy',
                'difficulty': 'intermediate',
                'url': 'https://www.udemy.com/machine-learning',
                'interests': ['python', 'machine-learning', 'data-science']
            }
        ]
        
        for course_info in courses_data:
            course = Course(
                title=course_info['title'],
                description=course_info['description'],
                platform=course_info['platform'],
                difficulty=course_info['difficulty'],
                url=course_info['url']
            )
            db.session.add(course)
            db.session.flush()
            
            # Add interests to course
            for interest_name in course_info['interests']:
                interest = Interest.query.filter_by(name=interest_name).first()
                if interest:
                    course.interests.append(interest)
        
        db.session.commit()
        print("✅ Database initialized with sample data!")

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/users', methods=['POST'])
def create_user():
    data = request.json
    print(f"📝 Processing user: {data}")
    
    try:
        # Check if user already exists
        existing_user = User.query.filter_by(email=data['email']).first()
        if existing_user:
            user = existing_user
            print(f"✅ Using existing user: {user.email}")
        else:
            # Create new user
            user = User(
                name=data['name'],
                email=data['email'], 
                experience_level=data['experience_level']
            )
            db.session.add(user)
            db.session.commit()
            print(f"✅ Created new user: {user.email}")
        
        # Clear existing interests and add new ones
        user.interests = []
        for interest_name in data.get('interests', []):
            interest = Interest.query.filter_by(name=interest_name).first()
            if interest:
                user.interests.append(interest)
                print(f"➕ Added interest: {interest_name}")
            else:
                print(f"⚠️ Interest not found: {interest_name}")
        
        db.session.commit()
        print(f"✅ User {user.email} processed successfully with {len(user.interests)} interests")
        
        return jsonify({
            'message': 'User processed successfully',
            'user_id': user.id
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Error in create_user: {str(e)}")
        return jsonify({'error': 'User creation failed'}), 500

@app.route('/api/recommendations/<int:user_id>', methods=['GET'])
def get_recommendations(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        print(f"🎯 Getting recommendations for user: {user.name}")
        print(f"🎯 User interests: {[interest.name for interest in user.interests]}")
        
        # If user has no interests, return some default courses
        if not user.interests:
            print("⚠️ User has no interests, returning popular courses")
            popular_courses = Course.query.limit(5).all()
            recommended_courses = []
            for course in popular_courses:
                recommended_courses.append({
                    'id': course.id,
                    'title': course.title,
                    'description': course.description,
                    'platform': course.platform,
                    'difficulty': course.difficulty,
                    'url': course.url,
                    'matching_interests': ['popular'],
                    'score': 1
                })
        else:
            # Get courses that match user's interests
            user_interest_names = [interest.name for interest in user.interests]
            recommended_courses = []
            
            for course in Course.query.all():
                course_interest_names = [interest.name for interest in course.interests]
                # Check if course has any matching interests with user
                matching_interests = set(user_interest_names) & set(course_interest_names)
                
                if matching_interests:
                    recommended_courses.append({
                        'id': course.id,
                        'title': course.title,
                        'description': course.description,
                        'platform': course.platform,
                        'difficulty': course.difficulty,
                        'url': course.url,
                        'matching_interests': list(matching_interests),
                        'score': len(matching_interests)
                    })
            
            # Sort by score
            recommended_courses.sort(key=lambda x: x['score'], reverse=True)
        
        print(f"✅ Found {len(recommended_courses)} recommended courses")
        return jsonify({
            'user': {
                'name': user.name,
                'email': user.email,
                'experience_level': user.experience_level,
                'interests': [interest.name for interest in user.interests]
            },
            'recommendations': recommended_courses
        })
        
    except Exception as e:
        print(f"❌ Error getting recommendations: {str(e)}")
        return jsonify({'error': 'Failed to get recommendations'}), 500

# Add the endpoint that matches your frontend expectation
@app.route('/api/users/<int:user_id>/recommendations', methods=['GET'])
def get_user_recommendations(user_id):
    """Alternative endpoint that matches your frontend expectation"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get recommendations (same logic as /api/recommendations/<user_id>)
        user_interest_names = [interest.name for interest in user.interests]
        recommended_courses = []
        
        for course in Course.query.all():
            course_interest_names = [interest.name for interest in course.interests]
            matching_interests = set(user_interest_names) & set(course_interest_names)
            
            if matching_interests:
                recommended_courses.append({
                    'id': course.id,
                    'title': course.title,
                    'description': course.description,
                    'platform': course.platform,
                    'difficulty': course.difficulty,
                    'url': course.url,
                    'matching_interests': list(matching_interests),
                    'score': len(matching_interests)
                })
        
        recommended_courses.sort(key=lambda x: x['score'], reverse=True)
        
        # Get limit from query parameter
        limit = request.args.get('limit', 10, type=int)
        
        return jsonify({
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'experience_level': user.experience_level,
                'interests': user_interest_names
            },
            'recommendations': recommended_courses[:limit]
        })
        
    except Exception as e:
        print(f"❌ Error in user recommendations: {str(e)}")
        return jsonify({'error': 'Failed to get recommendations'}), 500

@app.route('/api/debug', methods=['GET'])
def debug_info():
    """Debug endpoint to check database status"""
    try:
        users_count = User.query.count()
        courses_count = Course.query.count()
        interests_count = Interest.query.count()
        
        return jsonify({
            'users_count': users_count,
            'courses_count': courses_count,
            'interests_count': interests_count,
            'all_interests': [interest.name for interest in Interest.query.all()],
            'all_courses': [{'title': course.title, 'interests': [i.name for i in course.interests]} for course in Course.query.all()]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.after_request
def after_request(response):
    """Add CORS headers"""
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

if __name__ == '__main__':
    print("🚀 Starting Course Recommendation System...")
    init_db()
    print("📊 Database loaded with sample courses!")
    print("🌐 Server starting on http://localhost:5000")
    app.run(debug=True, port=5000)