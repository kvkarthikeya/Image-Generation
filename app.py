"""
Flask Image Generation App with OpenAI Integration
Main application file with routes and configuration
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-this')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///image_gen.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/generated_images'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

# Import and initialize models (after db is initialized)
from models import init_models
User, GeneratedImage = init_models(db)

# Import utilities
from utils.openai_helper import generate_image, enhance_prompt, PRESETS

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Routes
@app.route('/')
def index():
    """Homepage"""
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return redirect(url_for('register'))
        
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('register'))
        
        # Create new user
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password_hash=hashed_password)
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred during registration. Please try again.', 'danger')
            print(f"Registration error: {e}")
            return redirect(url_for('register'))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember', False)
        
        if not username or not password:
            flash('Please provide both username and password.', 'danger')
            return redirect(url_for('login'))
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=bool(remember))
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(next_page if next_page else url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            return redirect(url_for('login'))
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """User logout"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard showing generated images"""
    images = GeneratedImage.query.filter_by(user_id=current_user.id)\
        .order_by(GeneratedImage.created_at.desc()).all()
    return render_template('dashboard.html', images=images)


@app.route('/generate', methods=['GET', 'POST'])
@login_required
def generate():
    """Image generation page"""
    if request.method == 'POST':
        prompt = request.form.get('prompt')
        preset = request.form.get('preset', 'none')
        enhance = request.form.get('enhance', 'off') == 'on'
        size = request.form.get('size', '1024x1024')
        quality = request.form.get('quality', 'standard')
        
        if not prompt:
            flash('Please provide a prompt.', 'danger')
            return redirect(url_for('generate'))
        
        try:
            # Enhance prompt if requested
            if enhance:
                enhanced_prompt = enhance_prompt(prompt)
                if enhanced_prompt:
                    prompt = enhanced_prompt
                    flash(f'Prompt enhanced: "{prompt}"', 'info')
            
            # Apply preset if selected
            if preset != 'none' and preset in PRESETS:
                prompt = f"{PRESETS[preset]['prefix']} {prompt} {PRESETS[preset]['suffix']}"
            
            # Generate image
            result = generate_image(prompt, size=size, quality=quality)
            
            if result['success']:
                # Save to database
                new_image = GeneratedImage(
                    user_id=current_user.id,
                    prompt=prompt,
                    image_url=result['url'],
                    revised_prompt=result.get('revised_prompt'),
                    preset=preset if preset != 'none' else None,
                    size=size,
                    quality=quality
                )
                db.session.add(new_image)
                db.session.commit()
                
                flash('Image generated successfully!', 'success')
                return redirect(url_for('view_image', image_id=new_image.id))
            else:
                flash(f'Error generating image: {result["error"]}', 'danger')
                return redirect(url_for('generate'))
                
        except Exception as e:
            flash(f'An error occurred: {str(e)}', 'danger')
            print(f"Generation error: {e}")
            return redirect(url_for('generate'))
    
    return render_template('generate.html', presets=PRESETS)


@app.route('/image/<int:image_id>')
@login_required
def view_image(image_id):
    """View a specific generated image"""
    image = GeneratedImage.query.get_or_404(image_id)
    
    # Ensure user owns this image
    if image.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    
    return render_template('view_image.html', image=image)


@app.route('/delete/<int:image_id>', methods=['POST'])
@login_required
def delete_image(image_id):
    """Delete a generated image"""
    image = GeneratedImage.query.get_or_404(image_id)
    
    if image.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        db.session.delete(image)
        db.session.commit()
        flash('Image deleted successfully.', 'success')
    except Exception as e:
        flash('Error deleting image.', 'danger')
        print(f"Delete error: {e}")
    
    return redirect(url_for('dashboard'))


@app.route('/api/enhance-prompt', methods=['POST'])
@login_required
def api_enhance_prompt():
    """API endpoint to enhance prompts"""
    data = request.get_json()
    prompt = data.get('prompt', '')
    
    if not prompt:
        return jsonify({'success': False, 'error': 'No prompt provided'}), 400
    
    enhanced = enhance_prompt(prompt)
    
    if enhanced:
        return jsonify({'success': True, 'enhanced_prompt': enhanced})
    else:
        return jsonify({'success': False, 'error': 'Failed to enhance prompt'}), 500


# Database initialization
def init_db():
    """Initialize database"""
    with app.app_context():
        db.create_all()
        print("Database initialized successfully!")


if __name__ == '__main__':
    # Initialize database on first run
    init_db()
    
    # Run the app
    app.run(debug=True, host='0.0.0.0', port=5000)
