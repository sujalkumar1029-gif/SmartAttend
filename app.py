from flask import Flask
from config import Config
from extensions import db, login_manager
from flask_login import current_user
import os
import secrets

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from models import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Global context: pending approvals badge + today date
    @app.context_processor
    def inject_globals():
        from datetime import date
        ctx = {'today': str(date.today())}
        if current_user.is_authenticated and current_user.role == 'admin':
            from models import ApprovalRequest
            ctx['pending_approvals_count'] = ApprovalRequest.query.filter_by(status='pending').count()
        return ctx

    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.teacher import teacher_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')

    @app.route('/')
    def index():
        from flask import redirect, url_for
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('teacher.dashboard'))
        return redirect(url_for('auth.login'))

    with app.app_context():
        db.create_all()
        seed_demo_data()

    return app

def get_bootstrap_credentials():
    """Resolve the first-run admin account.

    ADMIN_USERNAME / ADMIN_EMAIL / ADMIN_NAME shape the account.
    ADMIN_PASSWORD sets the password. Without it we generate a random one and
    print it once — there is no shared default password to forget to rotate.
    """
    username = (os.environ.get('ADMIN_USERNAME') or 'admin').strip()
    email = (os.environ.get('ADMIN_EMAIL') or 'admin@smartattend.local').strip()
    name = (os.environ.get('ADMIN_NAME') or 'System Administrator').strip()
    password = os.environ.get('ADMIN_PASSWORD')
    generated = False

    if not password:
        password = secrets.token_urlsafe(18)
        generated = True

    return username, email, name, password, generated


def seed_demo_data():
    from models import User

    if User.query.first():
        return

    username, email, name, password, generated = get_bootstrap_credentials()

    admin = User(username=username, name=name, role='admin',
                 email=email, department='Administration',
                 employee_id='ADM001', is_active_account=True)
    admin.set_password(password)

    db.session.add(admin)
    db.session.commit()

    if generated:
        print("=" * 66)
        print(" FIRST-RUN ADMIN — this password is shown once and not stored")
        print(f"   username: {username}")
        print(f"   password: {password}")
        print(" Set ADMIN_USERNAME / ADMIN_EMAIL / ADMIN_PASSWORD before the")
        print(" first boot to control it instead.")
        print("=" * 66)
    else:
        print(f"First-run admin '{username}' created from ADMIN_PASSWORD.")
        if len(password) < 12:
            print("[WARN] ADMIN_PASSWORD is shorter than 12 characters.")

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
