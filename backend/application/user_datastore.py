from flask_security import SQLAlchemyUserDatastore
from application.models import User, Role
from application.database import db

user_datastore = SQLAlchemyUserDatastore(db, User, Role)