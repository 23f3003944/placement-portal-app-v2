from flask_restful import Resource
from flask import request, jsonify, make_response, current_app
from flask_security import utils, auth_token_required, current_user, roles_required, roles_accepted
from application.user_datastore import user_datastore
from application.database import db
from application.models import User, Role, Student, Company, Application, Drive
import os
from application.extensions import cache
from tasks import export_applications_csv
from flask import send_file
import io

class StudentProfile(Resource):
    @auth_token_required
    def get(self, user_id):
        student = User.query.get(user_id) if user_id else current_user
        if not student:
            return make_response(jsonify({'message': 'Profile not found'}), 404)

        response = {
            'id': student.student_info.id,
            'user_id': student.id,
            'name': student.name,
            'email': student.email,
            'department': student.student_info.department,
            'resume': student.student_info.resume,
            'status': student.student_info.status,
            'cgpa': student.student_info.cgpa,
            'grad_year': student.student_info.grad_year,
            'applications': []
        }

        if 'student' in [role.name for role in student.roles]:
            response['applications'] = [
                {
                    'id': app.id,
                    'drive_title': app.drive.title,
                    'company_name': app.drive.company.user.name,
                    'status': app.status,
                    'interview_date': app.interview_date.strftime('%Y-%m-%d') if app.interview_date else None,
                    'feedback': app.feedback,
                    'offer_letter_url': f'offers/offer_{app.id}.pdf' if app.status == 'Accepted' else None
                } for app in student.student_info.applications
            ]
        
        return make_response(jsonify(response), 200)

    @auth_token_required
    @roles_required('student')
    def put(self):        
        department = request.form.get('department')
        resume_file = request.files.get('resume')
        cgpa = request.form.get('cgpa')
        grad_year = request.form.get('grad_year')

        if department:
            valid_departments = ['Computer Science', 'Electrical Engineering', 'Mechanical Engineering', 'Civil Engineering', 'Electronics and Communication', 'Information Technology', 'Chemical Engineering', 'Data Science', 'None']
            if department not in valid_departments:
                return make_response(jsonify({'message': f'Department must be one of {valid_departments}'}), 400)
            current_user.student_info.department = department
        
        if cgpa:
            try:
                cgpa = float(cgpa)
                if cgpa < 0.00 or cgpa > 10.00:
                    return make_response(jsonify({'message': 'CGPA must be between 0.00 and 10.00'}), 400)
                current_user.student_info.cgpa = cgpa
            except ValueError:
                return make_response(jsonify({'message': 'Invalid CGPA value'}), 400)
        
        if grad_year:
            if not grad_year.isdigit() or int(grad_year) < 2000 or int(grad_year) > 2030:
                return make_response(jsonify({'message': 'Graduation year must be between 2000 and 2030'}), 400)
            current_user.student_info.grad_year = int(grad_year)
        
        if resume_file:
            email_prefix = current_user.email.split('@')[0]
            folder_path = os.path.join(current_app.config['RESUME_FOLDER'], 'resume_uploads')
            if not os.path.exists(folder_path):
                os.makedirs(folder_path)
            file_name = f"{email_prefix}_{resume_file.filename}"
            file_path = os.path.join(folder_path, file_name)
            resume_file.save(file_path)
            resume_url = f"resume_uploads/{file_name}"
            current_user.student_info.resume = resume_url
        
        db.session.commit()
        return make_response(jsonify({'message': 'Profile updated successfully'}), 200)
    
    
class StudentApply(Resource):
    @auth_token_required
    @roles_required('student')
    def post(self, drive_id):
        if current_user.student_info.status != 'Active':
            return make_response(jsonify({'message': 'Your account is not active'}), 403)

        existing = Application.query.filter_by(student_id=current_user.student_info.id, drive_id=drive_id).first()
        if existing:
            return make_response(jsonify({'message': 'Already applied!'}), 400)

        new_app = Application(
            student_id=current_user.student_info.id,
            drive_id=drive_id,
            status='Applied'
        )
        db.session.add(new_app)
        db.session.commit()
        return make_response(jsonify({'message': 'Applied successfully'}), 201)
    

    @auth_token_required
    def get(self, drive_id):
        
        application = Application.query.filter_by(drive_id=drive_id,student_id=current_user.student_info.id).first()

        if not application:
            return make_response(jsonify({'message': 'Application not found'}), 404)

        return make_response(jsonify({
            'id': application.id,
            'status': application.status,
            'student_name': application.student.user.name,
            'drive_title': application.drive.title,
            'company_name': application.drive.company.user.name,
            'date': application.date.strftime('%Y-%m-%d')
        }), 200)
    

class StudentDashboard(Resource):
    @auth_token_required
    @roles_required('student')
    @cache.cached(timeout=60, key_prefix=lambda: f"student_{current_user.id}_dashboard")
    def get(self):
        companies = Company.query.filter_by(approval_status='Approved').all()
        all_companies = []
        for c in companies:
            all_companies.append({
                'id': c.id,
                'user_id': c.user.id,
                'name': c.user.name,
                'ongoing_drives_count': len([d for d in c.drives if d.status == 'Ongoing'])
            })
        my_apps = []
        for app in current_user.student_info.applications:
            my_apps.append({
                'id': app.id,
                'drive_id': app.drive_id,
                'drive_title': app.drive.title,
                'company_name': app.drive.company.user.name,
                'status': app.status
            })

        return make_response(jsonify({
            'all_companies': all_companies,
            'my_applications': my_apps
        }), 200)

class StudentCompanyView(Resource):
    @auth_token_required
    def get(self, company_id):
        if 'student' not in [role.name for role in current_user.roles]:
            return make_response(jsonify({'message': 'You are not authorised'}), 403)
            
        company = Company.query.get(company_id)
        if not company or company.approval_status != 'Approved':
            return make_response(jsonify({'message': 'Company not found'}), 404)
        
        return make_response(jsonify({
            'id': company.id,
            'name': company.user.name,
            'description': company.description,
            'website': company.website,
            'contact': company.contact,
            'drives': [{
                'id': d.id,
                'title': d.title,
                'deadline': d.deadline.strftime('%d/%m/%Y'),
                'status': d.status
            } for d in company.drives if d.status == 'Ongoing']
        }), 200)
    
class StudentApplications(Resource):

    @auth_token_required
    @roles_required('student')
    def get(self):

        student = current_user.student_info

        applications = Application.query.filter_by(
            student_id=student.id
        ).all()

        data = []

        for app in applications:
            data.append({
                "id": app.id,
                "drive_title": app.drive.title,
                "company_name": app.drive.company.user.name,
                "status": app.status,
                "date": app.date.strftime("%Y-%m-%d"),
                "interview_date": app.interview_date.strftime("%Y-%m-%d %H:%M") if app.interview_date else None,
                "feedback": app.feedback,
                "offer_letter_url": f'offers/offer_{app.id}.pdf' if app.status == 'Accepted' else None,
                "description": app.drive.description,
                "location": app.drive.location,
                "salary": app.drive.salary,
                "eligibility": app.drive.eligibility
            })

        return make_response(jsonify(data), 200)

class ExportCSV(Resource):
    @auth_token_required
    @roles_required('student')
    def get(self):
        task = export_applications_csv.delay(current_user.id, 'student')
        result = task.get(timeout=30)
        output = io.BytesIO(result.encode('utf-8'))
        output.seek(0)
        return send_file(output, mimetype='text/csv',
                        as_attachment=True,
                        download_name='applications.csv')