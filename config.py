"""
ShareDrop Configuration
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database
DATABASE_PATH = os.path.join(BASE_DIR, 'data.db')

# Security
SECRET_KEY = 'sharedrop-secret-key-change-in-production'

# Pagination
PER_PAGE = 20

# Admin credentials (username/password)
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'
