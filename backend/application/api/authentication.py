from flask_restful import Resource
from flask import request, jsonify, make_response, current_app
from flask_security import utils, auth_token_required, roles_accepted, current_user
from application.user_datastore import user_datastore
from application.database import db
from application.models import User, Role, Student, Company
import os


class Login(Resource):
    def post(self):
        login_credentials = request.get_json()

        if not login_credentials:
            result = {
                'message' : 'Please provide login credentials to continue!'
            }
            return make_response(jsonify(result), 400)
        
        email = login_credentials.get('email', None)
        password = login_credentials.get('password', None)
        if not email or not password:
            result = {
                'message' : 'Please enter email and password to login.'
            }
            return make_response(jsonify(result), 400)
        
        user = user_datastore.find_user(email=email)
        if not user:
            result = {
                'message' : 'User not found!! Kindly register'
            }
            return make_response(jsonify(result), 404)
        if not utils.verify_password(password, user.password):
            result = {
                'message' : 'Invalid password. Try again!!'
            }
            return make_response(jsonify(result), 401)
        if 'student' in [role.name for role in user.roles]:
            if user.student_info.status == 'Blacklisted':
                return make_response(jsonify({'message': 'Your account has been blacklisted.'}), 403)
        if 'company' in [role.name for role in user.roles]:
            if user.company_info.approval_status == 'Pending':
                return make_response(jsonify({'message': 'Your company profile is still under review.'}), 403)
            if user.company_info.approval_status == 'Rejected':
                return make_response(jsonify({'message': 'Your registration was not approved.'}), 403)
        if not user.active:
            return make_response(jsonify({'message': 'Account is inactive.'}), 403)
        utils.login_user(user)
        token = user.get_auth_token()
        response = {
            'message' : 'Login successful!',
            'user_details' : {
                'email' : user.email,
                'name' : user.name,
                'role' : user.roles[0].name,
                'token' : token,
                'id' : user.id
            }
        }
        return make_response(jsonify(response), 200)
    

class Logout(Resource):
    @auth_token_required
    def post(self):
        utils.logout_user()
        response = {
            'message' : 'User logged out successfully'
        }
        return make_response(jsonify(response), 200)
    

class RegisterStudent(Resource):
    def post(self):
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        department = request.form.get('department')
        resume = request.files.get('resume')
        cgpa = request.form.get('cgpa')
        grad_year = request.form.get('grad_year')
        
        if not name or not email or not password or not confirm_password or not department or not resume or not cgpa or not grad_year:
            return make_response(jsonify({'message': 'Please fill all the required details to register!'}), 400)
        if user_datastore.find_user(email=email):
            return make_response(jsonify({'message': 'User already exists. Please use a different email address or sign in to continue!'}), 400)
        if '@' not in email:
            return make_response(jsonify({'message': 'Invalid email address. Try again!'}), 400)
        if len(password)<8 or len(password)>15:
            return make_response(jsonify({'message': 'The password must be 8-15 characters long!'}), 400)
        if password != confirm_password:
            return make_response(jsonify({'message': 'Password confirmation mismatch! Please try again.'}), 400)
        if not grad_year.isdigit() or int(grad_year) < 2000 or int(grad_year) > 2030:
            return make_response(jsonify({'message': 'Graduation year must be between 2000 and 2030!'}), 400)
        try:
            cgpa_float = float(cgpa)
            if cgpa_float < 0.00 or cgpa_float > 10.00:
                return make_response(jsonify({'message': 'CGPA must be between 0.00 and 10.00!'}), 400) 
        except ValueError:
            return make_response(jsonify({'message': 'Invalid CGPA format!'}), 400)
        
        email_prefix = email.split('@')[0]
        folder_path = os.path.join(current_app.config['RESUME_FOLDER'], 'resume_uploads')
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
        file_name = f"{email_prefix}_{resume.filename}"
        file_path = os.path.join(folder_path, file_name)
        resume.save(file_path)
        resume_url = f"resume_uploads/{file_name}"

        user = user_datastore.create_user(
            email=email,
            password=password,
            name=name,
            roles=['student'],
            active=True
        )
        new_student = Student(
            user=user,
            department=department,
            resume=resume_url,
            cgpa=cgpa_float,
            grad_year=int(grad_year)
        )
        db.session.add(new_student)
        db.session.commit()
        return make_response(jsonify({'message':'Student successfully registered! Login to access dashboard.'}), 201)


class RegisterCompany(Resource):
    def post(self):
        data = request.get_json()
        if not data:
            return make_response(jsonify({'message':'Please enter the required details to register the company!'}), 400)
        name = data.get('name')
        email = data.get('email')
        password = data.get('password')
        confirm_password = data.get('confirm_password')
        description = data.get('description')
        website = data.get('website')
        contact = data.get('contact')

        if not name or not email or not password or not confirm_password or not description or not website or not contact:
            return make_response(jsonify({'message': 'Please fill all the required details!'}), 400)
        if user_datastore.find_user(email=email):   
            return make_response(jsonify({'message': 'User already exists. Please use a different email address or sign in to continue!'}), 400)
        if '@' not in email:
            return make_response(jsonify({'message': 'Invalid email address. Try again!'}), 400)  
        if len(contact) != 10 or not contact.isdigit():
            return make_response(jsonify({'message': 'The contact number must be 10 digits long!Please try again.'}), 400) 
        if len(password)<8 or len(password)>15:
            return make_response(jsonify({'message': 'The password must be 8-15 characters long!'}), 400)   
        if password != confirm_password:
            return make_response(jsonify({'message': 'Password confirmation mismatch! Please try again.'}), 400)
        user = user_datastore.create_user(
            email=email,
            password=password,
            name=name,
            roles=['company'],
            active=True
        )
        new_company = Company(
            user=user,
            description=description,
            website=website,
            contact=contact
        )
        db.session.add(new_company)
        db.session.commit() 
        return make_response(jsonify({'message':"Company application successfully submitted! Wait for admin's approval."}), 201)
    
class ChangePassword(Resource): 
    @auth_token_required
    @roles_accepted('student', 'company')
    def post(self):
        data = request.get_json()
        if not data:
            return make_response(jsonify({'message':'Password details not provided!'}), 400)
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        confirm_new_password = data.get('confirm_new_password')

        if not current_password or not new_password or not confirm_new_password:
            return make_response(jsonify({'message': 'Please fill all the required details to change password!'}), 400)
        if len(new_password)<8 or len(new_password)>15:
            return make_response(jsonify({'message': 'The new password must be 8-15 characters long!'}), 400)   
        if new_password != confirm_new_password:
            return make_response(jsonify({'message': 'New password confirmation mismatch! Please try again.'}), 400)
        user = current_user
        if not utils.verify_password(current_password, user.password):
            return make_response(jsonify({'message': 'Invalid current password. Try again!!'}), 401)        
        user.password = new_password
        db.session.commit()
        return make_response(jsonify({'message': 'Password changed successfully!'}), 200)