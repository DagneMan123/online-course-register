@echo off
echo ========================================
echo Installing AI Quiz Generator Dependencies
echo ========================================
echo.

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Installing required packages...
pip install requests python-dotenv

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Run: python manage.py runserver
echo 2. Navigate to a lesson
echo 3. Click "Generate AI Quiz"
echo.
echo The AI quiz generator should now work!
echo ========================================
pause
