@echo off
echo ========================================
echo  FIX LOGIN CSRF ERROR
echo ========================================
echo.
echo This script will help you fix the CSRF login error.
echo.
echo STEP 1: Stop Django Server
echo ----------------------------------------
echo Please stop your Django server now:
echo Press Ctrl + C in the Django terminal
echo.
pause
echo.
echo STEP 2: Clear Browser Data
echo ----------------------------------------
echo Please do the following in your browser:
echo.
echo 1. Press: Ctrl + Shift + Delete
echo 2. Select: "Cookies and other site data"
echo 3. Select: "Cached images and files"
echo 4. Time range: "All time"
echo 5. Click "Clear data"
echo 6. Close ALL browser windows
echo.
pause
echo.
echo STEP 3: Restart Django Server
echo ----------------------------------------
echo Starting Django server...
echo.
python manage.py runserver
echo.
echo ========================================
echo  NEXT STEPS:
echo ========================================
echo.
echo 1. Open a NEW browser window
echo 2. Go to: http://127.0.0.1:8000/login/
echo 3. Try logging in with:
echo    Email: admin@eduflow.com
echo    Password: password123
echo.
echo ========================================
