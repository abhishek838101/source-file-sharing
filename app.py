import os
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your-secret-key'  # Replace with a secure secret key

# Configure the file upload directory
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# File where user data will be stored
USER_DATA_FILE = 'users.json'
FILE_METADATA_FILE = 'file_metadata.json'  # File to store metadata (upload date, size)

# Define an admin user
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = generate_password_hash('adminpassword')  # Admin password hashed

# Allowed file extensions check
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Function to load users from the JSON file
def load_users():
    if os.path.exists(USER_DATA_FILE):
        with open(USER_DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

# Function to save users to the JSON file
def save_users(users):
    with open(USER_DATA_FILE, 'w') as f:
        json.dump(users, f)

# Function to load file metadata
def load_file_metadata():
    if os.path.exists(FILE_METADATA_FILE):
        with open(FILE_METADATA_FILE, 'r') as f:
            return json.load(f)
    return {}

# Function to save file metadata
def save_file_metadata(metadata):
    with open(FILE_METADATA_FILE, 'w') as f:
        json.dump(metadata, f)

# Function to convert bytes to human-readable format (e.g., KB, MB, GB)
def human_readable_size(size_in_bytes):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_in_bytes < 1024.0:
            return f"{size_in_bytes:.2f} {unit}"
        size_in_bytes /= 1024.0
    return f"{size_in_bytes:.2f} PB"

# Index page route
@app.route('/')
def index():
    return render_template('index.html')

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    users = load_users()
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Check if the user is an admin
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD, password):
            session['username'] = username
            session['is_admin'] = True  # Flag as admin
            flash('Logged in successfully as Admin!', 'success')
            return redirect(url_for('dashboard'))
        
        # Check for regular users
        if username in users and check_password_hash(users[username], password):
            session['username'] = username
            session['is_admin'] = False  # Not an admin
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    return render_template('login.html')

# Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    users = load_users()
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('register.html')
        
        if username in users:
            flash('Username already exists!', 'danger')
            return render_template('register.html')
        
        # Hash the password and save user
        users[username] = generate_password_hash(password)
        save_users(users)
        flash('Registered successfully! You can now log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# Dashboard route (After login)
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        flash('You need to log in first', 'danger')
        return redirect(url_for('login'))
    
    # Load file metadata
    files_metadata = load_file_metadata()
    
    # List files and add metadata to them
    files = os.listdir(app.config['UPLOAD_FOLDER'])
    files_with_metadata = []

    for file in files:
        file_metadata = files_metadata.get(file, {})
        # Convert size to human-readable format
        readable_size = human_readable_size(file_metadata.get('size', 0))
        
        files_with_metadata.append({
            'filename': file,
            'upload_date': file_metadata.get('upload_date', 'Unknown'),
            'size': readable_size,
        })

    # Sort the files by the upload date in descending order
    sorted_files = sorted(files_with_metadata, key=lambda x: x['upload_date'], reverse=True)

    return render_template('dashboard.html', files=sorted_files)

# File upload route
@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if 'username' not in session:
        flash('You need to log in first', 'danger')
        return redirect(request.url)
    
    if request.method == 'POST':
        if 'files' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        
        files = request.files.getlist('files')  # Get all selected files
        if not files:
            flash('No selected file', 'danger')
            return redirect(request.url)
        
        uploaded_files = []
        for file in files:
            if file and allowed_file(file.filename):
                filename = file.filename  # Store just the filename
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                # Get file metadata: size and upload date
                size = os.path.getsize(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                upload_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                # Load existing file metadata
                files_metadata = load_file_metadata()

                # Save new file metadata
                files_metadata[filename] = {'size': size, 'upload_date': upload_date}
                save_file_metadata(files_metadata)

                uploaded_files.append(filename)

        flash(f'Files uploaded successfully: {", ".join(uploaded_files)}', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('upload.html')

# Route to download a file
@app.route('/download/<filename>')
def download(filename):
    try:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)
    except FileNotFoundError:
        flash("File not found.", "danger")
        return redirect(url_for('dashboard'))
    


# Route to delete a file (admin only)
@app.route('/delete/<filename>', methods=['POST'])
def delete_file(filename):
    if 'username' not in session or not session.get('is_admin'):
        flash('You need to be an admin to delete files', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        os.remove(file_path)  # Delete the file from the server

        # Remove metadata
        files_metadata = load_file_metadata()
        if filename in files_metadata:
            del files_metadata[filename]
            save_file_metadata(files_metadata)

        flash(f'{filename} has been deleted successfully.', 'success')
    except FileNotFoundError:
        flash("File not found.", 'danger')
    
    return redirect(url_for('dashboard'))

# Logout route
@app.route('/logout')
def logout():
    session.clear()  # Clear session data to log the user out
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
