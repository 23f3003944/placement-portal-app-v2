from flask_restful import Resource
from flask import request, jsonify, make_response
from flask_security import utils, auth_token_required, roles_required, current_user
from application.database import db
from application.models import User, Student, Company, Drive as DriveModel

class AdminCompanyDashboard(Resource):
    @auth_token_required
    @roles_required('admin')
    def get(self):        
        companies = Company.query.all()
        company_list = []
        for company in companies:
            company_list.append({
                'id': company.id,
                'user_id': company.user_id,
                'name': company.user.name,
                'email': company.user.email,
                'description': company.description,
                'approval_status': company.approval_status,
                'website': company.website,
                'contact': company.contact
            })

        drives = DriveModel.query.all()
        drives_list = []
        for drive in drives:
            drives_list.append({
                'id': drive.id,
                'company_name': drive.company.user.name,
                'title': drive.title,
                'description': drive.description,
                'location': drive.location,
                'salary': drive.salary,
                'eligibility': drive.eligibility,
                'deadline': drive.deadline.strftime('%d/%m/%Y'),
                'status': drive.status
            })
        
        return make_response(jsonify({'companies': company_list, 'drives': drives_list}), 200)

class CompanyAction(Resource):
    @auth_token_required
    @roles_required('admin')
    def put(self, user_id): 
        if not user_id:
            return make_response(jsonify({'message': 'User ID is required'}), 400)       
        company = User.query.get(user_id)
        if not company:
            return make_response(jsonify({'message': 'Company profile not found'}), 404)
        
        data = request.get_json()
        action = data.get('action') if data else request.args.get('action')

        if action == 'approve':
            company.company_info.approval_status = 'Approved'
            message = f'{company.name} approved successfully'
        elif action == 'reject':
            company.company_info.approval_status = 'Rejected'
            message = f'{company.name} rejected successfully'
        elif action == 'blacklist':
            company.company_info.approval_status = 'Blacklisted'
            for drive in company.company_info.drives:
                if drive.status == 'Ongoing':
                    drive.status == 'Blacklisted'
            message = f'{company.name} blacklisted successfully'
        elif action == 'reactivate':
            company.company_info.approval_status = 'Approved'
            message = f'{company.name} activated successfully'
        else:
            return make_response(jsonify({'message': 'Invalid action'}), 400)
        
        db.session.commit()
        return make_response(jsonify({'message': message}), 200)

class AdminStudentDashboard(Resource):
    @auth_token_required
    @roles_required('admin')
    def get(self):        
        students = Student.query.all()
        student_list = []
        application_list = []
        for s in students:
            student_list.append({
                'id': s.id,
                'user_id': s.user_id,
                'name': s.user.name,
                'email': s.user.email,
                'department': s.department,
                'resume': s.resume,
                'status': s.status,
                'cgpa': s.cgpa,
                'grad_year': s.grad_year
            })
            for application in s.applications:
                application_list.append({
                'id': application.id,
                'student_id': application.student_id,
                'student_name': s.user.name,
                'drive_id': application.drive_id,
                'drive_title': application.drive.title,
                'company_name': application.drive.company.user.name,
                'status': application.status,
                'date': application.date.strftime('%Y-%m-%d') if application.date else ''
            })
        
        return make_response(jsonify({'students': student_list, 'applications': application_list}), 200)
    
    @auth_token_required
    @roles_required('admin')
    def put(self):
        data = request.get_json()
        action = data.get('action')
        user_id = data.get('id')
        student = User.query.get(user_id)
        if not student:
            return make_response(jsonify({'message': 'Student not found'}), 404)

        if action == 'blacklist':
            student.student_info.status = 'Blacklisted'
            message = f'{student.name} blacklisted successfully'
        elif action == 'activate':
            student.student_info.status = 'Active'
            message = f'{student.name} activated successfully'
        else:
            return make_response(jsonify({'message': 'Invalid action'}), 400)

        db.session.commit()
        return make_response(jsonify({'message': message}), 200)

class AdminDriveAction(Resource):
    @auth_token_required
    @roles_required('admin')
    def put(self, drive_id):
        drive = DriveModel.query.get(drive_id)
        if not drive:
            return make_response(jsonify({'message': 'Drive not found'}), 404)

        data = request.get_json()
        action = data.get('action')

        if action == 'approve':
            drive.status = 'Ongoing'
            message = f"{drive.title} is successfully approved and is now Ongoing!"
        elif action == 'reject':
            drive.status = 'Rejected'
            message = f"{drive.title} is rejected."
        elif action == 'blacklist':
            drive.status = 'Blacklisted'
            message = f"{drive.title} is blacklisted." 
        elif action == 'complete':
            drive.status = 'Closed'
            message = f"{drive.title} is now marked as complete."  
        elif action == 'reactivate':
            drive.status = 'Ongoing'
            message = f"{drive.title} is reactivated and is now Ongoing"
        else:
            return make_response(jsonify({'message': 'Invalid action'}), 400)

        db.session.commit()
        return make_response(jsonify({'message': message}), 200)