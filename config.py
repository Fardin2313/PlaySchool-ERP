import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'playschool_super_secret_key_2024')
    
    # MySQL Config - Change these to your MySQL settings
    MYSQL_HOST     = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER     = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DB       = os.environ.get('MYSQL_DB', 'playschool_db')
    MYSQL_PORT     = int(os.environ.get('MYSQL_PORT', 3306))
    
    UPLOAD_FOLDER  = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'mp4', 'docx', 'doc'}
