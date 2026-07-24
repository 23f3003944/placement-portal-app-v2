from datetime import datetime
from flask_restful import Resource
from flask import request, jsonify, make_response
from flask_security import utils, auth_token_required, roles_required, current_user
from application.database import db
from application.models import Application, User, Role, Student, Company, Drive
from application.extensions import cache

class CompanyDashboard(Resource):
    @auth_token_required
    @roles_required('company')
    @cache.cached(timeout=120, key_prefix=lambda: f"company_{current_user.id}_dashboard")
    def get(self):
        company = current_user.company_info
        drives = company.drives
        
        drives_list = []
        for drive in drives:
            drives_list.append({
                'id': drive.id,
                'title': drive.title,
                'deadline': drive.deadline.strftime('%d/%m/%Y'),
                'status': drive.status
            })
            
        return make_response(jsonify({'drives': drives_list}), 200)

class CompanyProfile(Resource):
    @auth_token_required
    def get(self, user_id):
        if user_id:
            user = User.query.get(user_id)
            if not user:
                return make_response(jsonify({'message': 'Company not found'}), 404)
        else:
            return make_response(jsonify({'message': 'User ID is required'}), 400)
        company = user.company_info
        response = {
            'id': company.id,
            'user_id': company.user.id,
            'name': company.user.name,
            'email': company.user.email,
            'description': company.description,
            'approval_status': company.approval_status,
            'website': company.website,
            'contact': company.contact,
            'drives': [{
                'id': d.id,
                'title': d.title,
                'deadline': d.deadline.strftime('%d/%m/%Y'),
                'status': d.status
            } for d in company.drives]
        }
        return make_response(jsonify(response), 200)
    
    @auth_token_required
    @roles_required('company')
    def put(self):         
        data = request.get_json()
        description = data.get('description')   
        contact = data.get('contact')

        if description:
            current_user.company_info.description = description
        
        if contact:
            if len(contact) != 10 or not contact.isdigit():
                return make_response(jsonify({'message': 'Invalid contact number. Please enter a 10-digit number.'}), 400)
            current_user.company_info.contact = contact
        
        db.session.commit()
        return make_response(jsonify({'message': 'Profile updated successfully'}), 200)

class JobDrive(Resource):
    @auth_token_required
    def get(self, drive_id):
        if not drive_id:
            return make_response(jsonify({'message': 'Drive ID is required'}), 400)

        drive = Drive.query.get(drive_id)
        if not drive:
            return make_response(jsonify({'message': 'Drive not found'}), 404)
        
        drive_data = {
            'id': drive.id,
            'company_id': drive.company_id,
            'company_name': drive.company.user.name,
            'title': drive.title,
            'description': drive.description,
            'location': drive.location,
            'salary': drive.salary,
            'eligibility': drive.eligibility,
            'deadline': drive.deadline.strftime('%Y-%m-%d'), 
            'status': drive.status,
            'cgpa_required': drive.cgpa_required,
            'year_required': drive.year_required,
            'dept_required': drive.dept_required,
            'application_count': len(drive.applications)
        }
        user_roles = [role.name for role in current_user.roles]
        if 'admin' in user_roles or ('company' in user_roles and current_user.company_info.id == drive.company_id):
            drive_data['applications'] = [
                {
                    'id': app.id, 
                    'student_id': app.student_id, 
                    'student_name': app.student.user.name,
                    'resume': app.student.resume,
                    'status': app.status
                } for app in drive.applications
            ]
            
        return make_response(jsonify(drive_data), 200)
    
    @auth_token_required
    @roles_required('company')
    def post(self): 
        if current_user.company_info.approval_status != 'Approved':
            return make_response(jsonify({'message': 'You are not authorised to create drives!'}))       
        data = request.get_json()
        title = data.get('title')
        description = data.get('description')
        location = data.get('location')
        salary = data.get('salary')
        eligibility = data.get('eligibility')
        deadline = data.get('deadline')
        cgpa_required = data.get('cgpa_required')
        year_required = data.get('year_required')       
        dept_required = data.get('dept_required')

        if not all([title, description, eligibility, deadline]):
            return make_response(jsonify({'message': 'All fields are required'}), 400)
        if cgpa_required in [None, '']:
            cgpa_required = None
        else:
            try:
                cgpa_required = float(cgpa_required)
                if cgpa_required < 0.0 or cgpa_required > 10.0:
                    return make_response(jsonify({'message': 'CGPA must be between 0.00 and 10.00'}), 400)
            except ValueError:
                return make_response(jsonify({'message': 'Invalid CGPA value'}), 400)
            
        if year_required in [None, '']:
            year_required = None
        else:
            try:
                year_required = int(year_required)
                if year_required < 2000 or year_required > 2030:
                    return make_response(jsonify({'message': 'Graduation year must be between 2000 and 2030'}), 400)
            except ValueError:
                return make_response(jsonify({'message': 'Invalid graduation year value'}), 400)
         
        if dept_required in [None, '']:
            dept_required = None
        else:
            valid_departments = ['Computer Science', 'Electrical Engineering', 'Mechanical Engineering', 'Civil Engineering', 'Electronics and Communication', 'Information Technology', 'Chemical Engineering', 'Data Science', 'Other']
            if dept_required not in valid_departments:
                return make_response(jsonify({'message': f'Department must be one of {valid_departments}'}), 400)
        
        if salary in [None, '']:
            salary = None
        else:
            try:
                salary = int(salary)
                if salary < 0:
                    return make_response(jsonify({'message': 'Salary must be a non-negative integer'}), 400)
            except ValueError:
                return make_response(jsonify({'message': 'Invalid salary value'}), 400)
            
        try:
            deadline_obj = datetime.strptime(deadline, '%Y-%m-%d')
        except ValueError:
            return make_response(jsonify({'message': 'Invalid date format'}), 400)

        new_drive = Drive(
            company_id=current_user.company_info.id,
            title=title,
            description=description,
            location=location,
            salary=salary,
            eligibility=eligibility,
            deadline=deadline_obj,
            cgpa_required=cgpa_required,
            year_required=year_required,    
            dept_required=dept_required
        )
        db.session.add(new_drive)
        db.session.commit()
        return make_response(jsonify({'message': 'Drive created successfully'}), 201)
    
    @auth_token_required
    @roles_required('company')
    def put(self, drive_id):
        drive = Drive.query.get(drive_id)
        if not drive or drive.company_id != current_user.company_info.id:
            return make_response(jsonify({'message': 'Drive not found'}), 404)
        
        data = request.get_json()
        action = data.get('action')
        if action == 'complete':
            drive.status = 'Closed'
            db.session.commit()
            message = 'Drive marked as completed successfully'
        elif action == 'delete':
            db.session.delete(drive)
            db.session.commit()
            message = 'Drive deleted successfully'
            return make_response(jsonify({'message': message}), 200)
        else:
            drive.description = data.get('description', drive.description)
            drive.location = data.get('location', drive.location)
            drive.salary = data.get('salary', drive.salary)
            drive.eligibility = data.get('eligibility', drive.eligibility)
            drive.cgpa_required = data.get('cgpa_required', drive.cgpa_required)
            drive.year_required = data.get('year_required', drive.year_required)
            drive.dept_required = data.get('dept_required', drive.dept_required)
        
            deadline = data.get('deadline')
            if deadline:
                try:
                    drive.deadline = datetime.strptime(deadline, '%Y-%m-%d')
                except ValueError:
                    pass 

            db.session.commit()
            return make_response(jsonify({'message': 'Drive updated successfully'}), 200)

class ApplicationStatusChange(Resource):
    @auth_token_required
    @roles_required('company')
    def post(self, application_id):
        if not application_id:
            return make_response(jsonify({'message': 'Application ID is required'}), 400)
            
        application = Application.query.get(application_id)
        if not application or application.drive.company_id != current_user.company_info.id:
            return make_response(jsonify({'message': 'Application not found'}), 404)
        
        data = request.get_json()
        status = data.get('status')
        interview_date = data.get('interview_date')
        feedback = data.get('feedback')

        if interview_date:
            from datetime import datetime
            application.interview_date = datetime.strptime(interview_date, '%Y-%m-%d')
        if feedback:
            application.feedback = feedback
        if status:
            application.status = status

        db.session.commit()
        return make_response(jsonify({'message': f'Application updated successfully'}), 200)
    
class ApplicationDetailView(Resource):
    @auth_token_required
    def get(self, application_id):
        app = Application.query.get(application_id)
        if not app:
            return make_response(jsonify({'message': 'Application not found'}), 404)
        
        student = Student.query.get(app.student_id)
        student_user = User.query.get(student.user_id) 
        drive = Drive.query.get(app.drive_id)
        
        if current_user.has_role('company') and current_user.company_info.id != drive.company_id:
            return make_response(jsonify({'message': 'Unauthorized'}), 403)

        return make_response(jsonify({
            'student_name': student_user.name,
            'student_email': student_user.email,
            'student_dept': student.department,
            'student_cgpa': student.cgpa,
            'student_resume': student.resume,
            'drive_title': drive.title,
            'status': app.status,
            'applied_on': app.date.strftime('%Y-%m-%d'),
            'interview_date': app.interview_date.strftime('%Y-%m-%d') if app.interview_date else 'Not Scheduled',
            'feedback': app.feedback or 'No feedback provided yet'
        }), 200)