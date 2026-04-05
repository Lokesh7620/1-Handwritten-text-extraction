from flask import Flask
from flask_login import LoginManager
from models import db, User
from auth import auth
from main import main
from config import Config
from database import init_db
import os

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    
    # Login Manager
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    app.register_blueprint(auth)
    app.register_blueprint(main)
    
    # Initialize DB (Moved out of cold-start path for Serverless environments)
    # init_db(app) # Run once separately or locally
    
    # Upload folder
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    return app


# ✅ ADD THIS LINE (IMPORTANT)
app = create_app()


# Local run
if __name__ == '__main__':
    app.run(debug=True)