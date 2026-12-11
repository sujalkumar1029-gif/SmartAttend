"""Full DB reset — wipes ALL data, then recreates the bootstrap admin.

Usage:
    python reset_admin.py --yes

The admin account is resolved exactly like a first boot: from
ADMIN_USERNAME / ADMIN_EMAIL / ADMIN_NAME / ADMIN_PASSWORD, or with a random
password generated and printed once when ADMIN_PASSWORD is not set.
"""
import sys

if '--yes' not in sys.argv:
    print("This deletes every department, class, subject, student, attendance")
    print("record and approval request in the database.")
    print("Re-run with --yes if that is what you want:")
    print("    python reset_admin.py --yes")
    raise SystemExit(1)

from app import create_app, get_bootstrap_credentials
from extensions import db
from models import User, Department, Class, Subject, Student, AttendanceRecord, ApprovalRequest

app = create_app()
with app.app_context():
    # Wipe everything in dependency order
    AttendanceRecord.query.delete()
    ApprovalRequest.query.delete()
    Student.query.delete()
    Subject.query.delete()
    Class.query.delete()
    Department.query.delete()
    User.query.delete()
    db.session.commit()

    username, email, name, password, generated = get_bootstrap_credentials()

    admin = User(
        username=username,
        name=name,
        role='admin',
        email=email,
        department='Administration',
        employee_id='ADM001',
        is_active_account=True,
    )
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()

    print(f"[OK] DB wiped. Admin ready: {admin.username}")
    if generated:
        print("=" * 66)
        print(" GENERATED ADMIN PASSWORD — shown once, not stored anywhere")
        print(f"   password: {password}")
        print("=" * 66)
    print(f"     Students: {Student.query.count()}, Departments: {Department.query.count()}, Users: {User.query.count()}")
