from celery import Celery
from celery.schedules import crontab
from datetime import datetime, timedelta
import csv, io
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

celery = Celery(
    'tasks',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/0'
)

celery.conf.beat_schedule = {
    'interview-reminders-daily': {
        'task': 'tasks.send_interview_reminders',
        'schedule': crontab(hour=8, minute=0),
    },
    'monthly-placement-report': {
        'task': 'tasks.generate_placement_reports',
        'schedule': crontab(day_of_month=1, hour=6, minute=0),
    },
}

@celery.task(name='tasks.send_interview_reminders')
def send_interview_reminders():
    from app import app
    from application.models import Application
    with app.app_context():
        tomorrow = datetime.utcnow() + timedelta(days=1)
        upcoming = Application.query.filter(
            Application.interview_date != None,
            Application.interview_date >= tomorrow.replace(hour=0, minute=0, second=0),
            Application.interview_date < tomorrow.replace(hour=23, minute=59, second=59)
        ).all()
        for application in upcoming:
            print(f"REMINDER: {application.student.user.name} has interview for {application.drive.title} tomorrow.")
        return f"Sent {len(upcoming)} reminders"

@celery.task(name='tasks.generate_placement_reports')
def generate_placement_reports():
    from app import app
    from application.models import Company
    with app.app_context():
        companies = Company.query.filter_by(approval_status='Approved').all()
        for company in companies:
            total = sum(len(drive.applications) for drive in company.drives)
            print(f"Monthly report for {company.user.name}: {total} total applications")
        return "Reports generated"

@celery.task(name='tasks.export_applications_csv')
def export_applications_csv(user_id, role):
    from app import app
    from application.models import Student, Company
    with app.app_context():
        output = io.StringIO()
        writer = csv.writer(output)

        if role == 'student':
            student = Student.query.filter_by(user_id=user_id).first()
            writer.writerow(['Drive', 'Company', 'Status', 'Interview Date', 'Feedback'])
            for app in student.applications:
                writer.writerow([
                    app.drive.title,
                    app.drive.company.user.name,
                    app.status,
                    app.interview_date.strftime('%Y-%m-%d') if app.interview_date else '',
                    app.feedback or ''
                ])
        elif role == 'company':
            company = Company.query.filter_by(user_id=user_id).first()
            writer.writerow(['Student', 'Drive', 'Status', 'Interview Date', 'Feedback'])
            for drive in company.drives:
                for application in drive.applications:
                    writer.writerow([
                        application.student.user.name,
                        drive.title,
                        application.status,
                        application.interview_date.strftime('%Y-%m-%d') if application.interview_date else '',
                        application.feedback or ''
                    ])

        return output.getvalue()