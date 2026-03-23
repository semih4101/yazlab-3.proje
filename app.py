from flask import Flask
from flask_login import LoginManager
from config import Config
from models import db, User
import os

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Database initialization
    db.init_app(app)
    
    # Login manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Lütfen giriş yapın.'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.user import user_bp
    from routes.api import api_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Home route
    @app.route('/')
    def index():
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Kargo Rota Planlama Sistemi</title>
            <meta charset="utf-8">
            <style>
                body { font-family: Arial, sans-serif; max-width: 600px; margin: 100px auto; text-align: center; }
                h1 { color: #333; }
                .btn { display: inline-block; padding: 10px 20px; margin: 10px; text-decoration: none; 
                       background: #007bff; color: white; border-radius: 5px; }
                .btn:hover { background: #0056b3; }
            </style>
        </head>
        <body>
            <h1>🚚 Kargo Rota Planlama Sistemi</h1>
            <p>Kocaeli Üniversitesi Kargo Yönetim Sistemi</p>
            <div>
                <a href="/auth/login" class="btn">Giriş Yap</a>
                <a href="/auth/register" class="btn">Kayıt Ol</a>
            </div>
        </body>
        </html>
        '''
    
    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
