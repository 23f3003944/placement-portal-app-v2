from application.database import db
from datetime import datetime
from flask_security import UserMixin, RoleMixin

class Role(db.Model, RoleMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False, unique=True)

class UserRoles(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(50), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean(), default=True)

    fs_uniquifier = db.Column(db.String(255), unique=True, nullable=False)
    fs_token_uniquifier = db.Column(db.String(255), unique=True, nullable=False)

    roles = db.relationship('Role', secondary='user_roles')
    student_info = db.relationship('Student', backref='user', lazy=True, uselist=False)
    company_info = db.relationship('Company', backref='user', lazy=True, uselist=False)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    department = db.Column(db.String(50), nullable=False)
    resume = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), db.CheckConstraint("status in ('Active','Blacklisted')"), default='Active', nullable=False)
    cgpa = db.Column(db.Float(), db.CheckConstraint('cgpa >= 0.00 AND cgpa <=10.00'), default=0.00, nullable=False)
    grad_year = db.Column(db.Integer, db.CheckConstraint('grad_year >=2000 AND grad_year <= 2030'), nullable=False)

    applications = db.relationship('Application', backref='student', uselist=True)

    __table_args__ = (
        db.CheckConstraint("department in ('Computer Science', 'Electrical Engineering', 'Mechanical Engineering', 'Civil Engineering', 'Electronics and Communication', 'Information Technology', 'Chemical Engineering', 'Data Science', 'None')", name='check_department'),
    )

class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    description = db.Column(db.String(1000), nullable=False)
    approval_status = db.Column(db.String(20), db.CheckConstraint("approval_status in ('Pending', 'Approved', 'Rejected', 'Blacklisted')"), default='Pending', nullable=False)
    website = db.Column(db.String(500), nullable=False)
    contact = db.Column(db.String(15), nullable=False)

    drives = db.relationship('Drive', backref='company', uselist=True, lazy=True)

class Drive(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('company.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(1000), nullable=False)
    location = db.Column(db.String(100))
    salary = db.Column(db.Integer)
    eligibility = db.Column(db.String(1000), nullable=False)
    deadline = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(50), db.CheckConstraint("status in ('Pending','Ongoing', 'Blacklisted', 'Closed','Rejected')"), default='Pending', nullable=False)
    cgpa_required = db.Column(db.Float(), db.CheckConstraint('cgpa_required >= 0.00 AND cgpa_required <=10.00'), default=0.00)
    year_required = db.Column(db.Integer, db.CheckConstraint('year_required >=2000 AND year_required <= 2030'), default=None)
    dept_required = db.Column(db.String(50), db.CheckConstraint("dept_required in ('Computer Science', 'Electrical Engineering', 'Mechanical Engineering', 'Civil Engineering', 'Electronics and Communication', 'Information Technology', 'Chemical Engineering', 'Data Science', 'None')"), default=None)

    applications = db.relationship('Application', backref='drive', cascade='all, delete-orphan', uselist=True, lazy=True)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    drive_id = db.Column(db.Integer, db.ForeignKey('drive.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20),db.CheckConstraint("status in ('Applied', 'Shortlisted', 'Selected', 'Rejected')"), default='Applied', nullable=False)
    interview_date = db.Column(db.DateTime, default=None)
    feedback = db.Column(db.String(1000), default=None)

    __table_args__ = (db.UniqueConstraint('student_id', 'drive_id', name='single_application'),)



