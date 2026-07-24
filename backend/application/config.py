import os

class Config:
    SECRET_KEY = "2c3ddf56b7bd68e4bfacbe2e754c5dbc77437905d37f915a58b5aced4eee9a0d"
    SQLALCHEMY_DATABASE_URI = "sqlite:///database.sqlite3"
    SECURITY_PASSWORD_SALT = "tJHHb8Q5pKDVnXgY4HXrZ7-lA8AQvVpYl7uBW-dUt_8"
    SECURITY_TOKEN_AUTHENTICATION_HEADER = "Authentication-Token"
    RESUME_FOLDER = os.path.join(os.getcwd(), 'static', 'resume_uploads')
    CELERY_BROKER_URL = 'redis://localhost:6379/0'
    CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_URL = 'redis://localhost:6379/0'
    CACHE_DEFAULT_TIMEOUT = 300
    
    

