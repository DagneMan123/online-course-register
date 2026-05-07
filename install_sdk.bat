@echo off
echo ========================================
echo Installing Google Generative AI SDK
echo ========================================
echo.

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Installing google-generativeai package...
pip install google-generativeai

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Run: python manage.py runserver
echo 2. Navigate to a lesson
echo 3. Click "Generate AI Quiz"
echo 4. Check terminal for output
echo.
echo The AI quiz generator should now work!
echo ========================================
pause
