@echo off
cd /d "%~dp0"
python -m venv venv || goto :error
call venv\Scripts\activate.bat
pip install -r requirements.txt || goto :error
python manage.py makemigrations loans || goto :error
python manage.py migrate || goto :error
python manage.py seed_demo || goto :error
python manage.py test loans || goto :error
echo Open http://127.0.0.1:8000 in your browser
python manage.py runserver
goto :eof
:error
echo Something failed. Read the message above.
pause
