
# This file contains the WSGI configuration required to serve up your
# web application at http://<your-username>.pythonanywhere.com/
# It works by setting the variable 'application' to a WSGI handler of some
# description.

import sys
import os

# Add your project directory to the sys.path
project_home = '/home/yourusername/mysite' # CHANGE THIS to your actual path
if project_home not in sys.path:
    sys.path = [project_home] + sys.path

# Set environment variables (if not using python-dotenv in code)
# os.environ["BOT_TOKEN"] = "YOUR_TOKEN"

# Import flask app
from flask_app import app as application
