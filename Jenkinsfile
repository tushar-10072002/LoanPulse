pipeline {
  agent any
  stages {
    stage('Install') { steps { sh 'python3 -m venv venv && venv/bin/pip install -r requirements.txt' } }
    stage('Migrate') { steps { sh 'venv/bin/python manage.py makemigrations loans && venv/bin/python manage.py migrate' } }
    stage('Test')    { steps { sh 'venv/bin/python manage.py test loans' } }
  }
}
