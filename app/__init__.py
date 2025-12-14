# app/__init__.py
import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_mail import Mail
from flask_socketio import SocketIO
from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
mail = Mail()
socketio = SocketIO()

login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Setup logging
    if not app.debug and not app.testing:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        file_handler = RotatingFileHandler(
            'logs/secure_messenger.log', 
            maxBytes=10240, 
            backupCount=10,
            encoding='utf-8'
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s '
            '[in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Secure Messenger startup')

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")

    # Register template filters
    from app.util import format_file_size, get_file_info
    app.jinja_env.filters['format_file_size'] = format_file_size
    app.jinja_env.filters['get_file_info'] = get_file_info

    # Register blueprints
    from app.auth import auth_bp
    from app.routes import main_bp
    from app.admin import admin_bp
    from app.profile import profile_bp
    from app.groups import groups_bp
    from app.communities import communities_bp
    from app.ai_tool import ai_tool_bp
    from app.ai_writer import ai_writer_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(profile_bp)
    app.register_blueprint(groups_bp)
    app.register_blueprint(communities_bp)
    app.register_blueprint(ai_tool_bp)
    app.register_blueprint(ai_writer_bp)

    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        app.logger.warning(f'404 error: {request.url}')
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.error(f'500 error: {error}')
        return render_template('errors/500.html'), 500

    @app.errorhandler(403)
    def forbidden_error(error):
        app.logger.warning(f'403 error: {request.url}')
        return render_template('errors/403.html'), 403

    @app.errorhandler(413)
    def too_large_error(error):
        app.logger.warning(f'413 error: File too large')
        return render_template('errors/413.html'), 413

    # Create database tables and default admin
    with app.app_context():
        try:
            db.create_all()
            app.logger.info("Database tables created successfully [OK]")
            
            from app.models import User
            admin_user = User.query.filter_by(username='admin').first()
            if not admin_user:
                admin_user = User(
                    username='admin',
                    email='admin@example.com',
                    first_name='System',
                    last_name='Administrator',
                    is_admin=True
                )
                admin_user.set_password('admin123')
                db.session.add(admin_user)
                db.session.commit()
                app.logger.info("Created default admin user [OK]")
                
        except Exception as e:
            app.logger.error(f"Error during database setup: {e}")

    return app

from app import models