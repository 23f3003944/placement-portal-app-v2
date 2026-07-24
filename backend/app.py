from flask import Flask
from application.extensions import db, cache
from flask_security import Security, hash_password
from flask_restful import Api
from flask_cors import CORS


from application.config import Config
from application.database import db
from application.user_datastore import user_datastore

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    cache.init_app(app)

    security = Security(app, user_datastore)

    api = Api(app, prefix='/api')

    return app, api

app, api = create_app()
CORS(app)

def seed_database():
    with app.app_context():
        db.create_all()

        admin_role = user_datastore.find_or_create_role(name='admin')
        student_role = user_datastore.find_or_create_role(name='student')
        company_role = user_datastore.find_or_create_role(name='company')

        if not user_datastore.find_user(email='admin@gmail.com'):
            user_datastore.create_user(email='admin@gmail.com', password=hash_password('12345678'), name='admin', roles=[admin_role])
        db.session.commit()
   

from application.api.authentication import Login, Logout, RegisterStudent, RegisterCompany, ChangePassword
from application.api.admin import AdminCompanyDashboard, CompanyAction, AdminStudentDashboard, AdminDriveAction
from application.api.company import CompanyProfile, JobDrive, ApplicationStatusChange, CompanyDashboard, ApplicationDetailView
from application.api.student import StudentProfile, StudentApply, StudentDashboard, StudentApplications, ExportCSV

api.add_resource(Login, '/login')
api.add_resource(Logout, '/logout')
api.add_resource(RegisterStudent, '/register_student')
api.add_resource(RegisterCompany, '/register_company')
api.add_resource(ChangePassword, '/change_password')
api.add_resource(AdminCompanyDashboard, '/admin/dashboard_company')
api.add_resource(CompanyAction, '/admin/company/<int:user_id>/action')
api.add_resource(AdminStudentDashboard, '/admin/dashboard_student')
api.add_resource(AdminDriveAction, '/admin/drive/<int:drive_id>/action')
api.add_resource(CompanyProfile, '/company/profile/<int:user_id>', '/company/profile')
api.add_resource(JobDrive, '/company/drive', '/company/drive/<int:drive_id>')
api.add_resource(ApplicationStatusChange, '/company/application/<int:application_id>')   
api.add_resource(CompanyDashboard, '/company/dashboard')
api.add_resource(StudentProfile, '/student/profile', '/student/profile/<int:user_id>')
api.add_resource(StudentApply, '/student/apply/<int:drive_id>')
api.add_resource(StudentDashboard, '/student/dashboard')
api.add_resource(StudentApplications, "/student/applications")
api.add_resource(ApplicationDetailView, '/company/application_details/<int:application_id>')
api.add_resource(ExportCSV, '/export/csv')



if __name__ == '__main__':
    seed_database()
    app.run(debug=True)

