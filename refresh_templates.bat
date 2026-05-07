@echo off
echo ========================================
echo  Django Template Refresh Helper
echo ========================================
echo.

echo Step 1: Clearing Python cache...
for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"
del /s /q *.pyc 2>nul

echo Step 2: Checking template file...
if exist "templates\courses\quiz_analytics.html" (
    echo ✓ Template file found
) else (
    echo ✗ Template file NOT found!
    pause
    exit
)

echo.
echo Step 3: Instructions to see changes:
echo.
echo 1. Stop Django server (Ctrl + C in the terminal)
echo 2. Run: python manage.py runserver
echo 3. Open browser and press: Ctrl + Shift + R (Hard Refresh)
echo.
echo OR
echo.
echo 1. Open Developer Tools (F12)
echo 2. Right-click refresh button
echo 3. Select "Empty Cache and Hard Reload"
echo.
echo ========================================
echo  Test File Created
echo ========================================
echo.
echo Open TEST_PREMIUM_HEADER.html in your browser
echo to see what the design should look like!
echo.
pause
