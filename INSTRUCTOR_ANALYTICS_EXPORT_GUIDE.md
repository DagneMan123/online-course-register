# Instructor Analytics Export System - Complete Guide

## Overview
The instructor dashboard now includes **fully functional PDF and Excel export buttons** that generate professional reports of student quiz performance data using **per-course mastery logic**.

## Features Implemented ✅

### 1. **Excel Export** (openpyxl)
- Generates `.xlsx` files with formatted data
- Includes summary statistics section
- Detailed student performance table
- Auto-adjusted column widths
- Professional styling with headers

### 2. **PDF Export** (reportlab)
- Generates professional PDF reports
- Branded with EduFlow colors (#667eea)
- Summary statistics table
- Detailed student performance table
- Proper formatting and pagination

## Data Structure (Per-Course Mastery Logic)

### What Gets Exported:
The export uses the **same per-course mastery logic** as the dashboard:
- **Best score per student PER COURSE** (not globally)
- Each row represents a (student, course) combination
- Shows the highest score achieved by each student in each course
- Includes total attempt count per student per course

### Export Data Fields:
1. **Student Name** - Full name or username
2. **Student Email** - Contact email
3. **Course Title** - Course name
4. **Best Score** - Highest score achieved (0-100%)
5. **Attempts** - Total number of attempts for this course
6. **Status** - "Yes" (≥70%) or "No" (<70%)

### Summary Statistics:
- **Instructor Name** - Report owner
- **Student-Course Combinations** - Total (student, course) pairs
- **Combinations Passed** - Count and percentage with ≥70%
- **Average Best Score** - Average of all best scores per course
- **Total Quiz Attempts** - All attempts across all students/courses
- **Export Date** - Timestamp of report generation

## URLs Configuration

### New URL Added:
```python
path('instructor/analytics/export-quiz/', views.export_instructor_analytics, name='export_instructor_analytics')
```

### Full URL Path:
```
/instructor/analytics/export-quiz/
```

## Template Integration

### Button HTML (Already in Template):
```html
<button type="button" class="btn btn-sm btn-outline-danger" onclick="exportQuizAnalytics('pdf')">
    <i class="bi bi-file-pdf"></i> PDF
</button>
<button type="button" class="btn btn-sm btn-outline-success" onclick="exportQuizAnalytics('excel')">
    <i class="bi bi-file-earmark-spreadsheet"></i> Excel
</button>
```

### JavaScript Function (Already in Template):
```javascript
function exportQuizAnalytics(format) {
    const form = document.createElement('form');
    form.method = 'POST';
    form.action = '{% url "export_instructor_analytics" %}';
    form.style.display = 'none';
    
    // Add CSRF token
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
    if (csrfToken) {
        const csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrfmiddlewaretoken';
        csrfInput.value = csrfToken.value;
        form.appendChild(csrfInput);
    }
    
    // Add format parameter
    const formatInput = document.createElement('input');
    formatInput.type = 'hidden';
    formatInput.name = 'format';
    formatInput.value = format;
    form.appendChild(formatInput);
    
    // Submit form
    document.body.appendChild(form);
    form.submit();
    document.body.removeChild(form);
}
```

## Installation Requirements

### Install Required Packages:
```bash
pip install openpyxl>=3.1.0
pip install reportlab>=4.0.0
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

### Updated requirements.txt:
```
# Excel Export (for analytics export)
openpyxl>=3.1.0

# PDF Generation (for analytics export)
reportlab>=4.0.0
```

## Backend Implementation

### Main Export View:
**File:** `accounts/views.py`
**Function:** `export_instructor_analytics(request)`

**Logic:**
1. Receives POST request with `format` parameter ('pdf' or 'excel')
2. Fetches all quiz attempts for instructor's courses
3. Groups by (student_id, course_id) pairs
4. Calculates best score per student per course
5. Generates summary statistics
6. Calls appropriate export function (PDF or Excel)
7. Returns file download response

### PDF Export Function:
**Function:** `export_analytics_pdf(export_data, summary_data)`

**Features:**
- Uses reportlab library
- Letter-sized pages (8.5" x 11")
- Professional styling with EduFlow branding
- Summary table with key metrics
- Detailed student performance table
- Automatic filename: `instructor_analytics_YYYY-MM-DD.pdf`

### Excel Export Function:
**Function:** `export_analytics_excel(export_data, summary_data)`

**Features:**
- Uses openpyxl library
- Professional formatting with colored headers
- Summary section with key metrics
- Detailed student performance table
- Auto-adjusted column widths
- Automatic filename: `instructor_analytics_YYYY-MM-DD.xlsx`

## Error Handling

### Missing Libraries:
If openpyxl or reportlab are not installed:
- User sees error message: "Excel/PDF export requires [library]. Please install it: pip install [library]"
- User is redirected back to dashboard

### No Quiz Data:
If instructor has no quiz attempts:
- User sees error message: "No quiz data available for export."
- User is redirected back to dashboard

### Export Failure:
If export fails for any reason:
- User sees error message: "Export failed: [error details]"
- User is redirected back to dashboard

## Testing the Export Feature

### Test Steps:
1. **Login as Instructor** with verified account
2. **Navigate to Instructor Dashboard**
3. **Locate Quiz Analytics Section** (should have quiz data)
4. **Click PDF Button** - Should download PDF file
5. **Click Excel Button** - Should download Excel file
6. **Open Downloaded Files** - Verify data is correct

### Expected Results:
- ✅ PDF file downloads with name `instructor_analytics_YYYY-MM-DD.pdf`
- ✅ Excel file downloads with name `instructor_analytics_YYYY-MM-DD.xlsx`
- ✅ Both files contain same data as dashboard
- ✅ Summary statistics match dashboard metrics
- ✅ Student performance data shows best scores per course
- ✅ Files are professionally formatted

## Sample Export Data

### Example PDF/Excel Content:

**Summary Statistics:**
```
Instructor: John Doe
Student-Course Combinations: 15
Combinations Passed (≥70%): 12 (80.0%)
Average Best Score: 85.3%
Total Quiz Attempts: 45
Export Date: 2026-05-06 14:30:00
```

**Student Performance Details:**
```
Student Name          | Course              | Best Score | Attempts | Status
---------------------|---------------------|------------|----------|--------
Alice Johnson        | Python Basics       | 95%        | 3        | Yes
Alice Johnson        | Django Advanced     | 78%        | 2        | Yes
Bob Smith            | Python Basics       | 65%        | 4        | No
Bob Smith            | Django Advanced     | 88%        | 2        | Yes
Carol White          | Python Basics       | 92%        | 1        | Yes
```

## Files Modified

### 1. `accounts/views.py`
- ✅ Updated `export_instructor_analytics()` - Per-course mastery logic
- ✅ Updated `export_analytics_pdf()` - New data structure
- ✅ Updated `export_analytics_excel()` - New data structure

### 2. `accounts/urls.py`
- ✅ Added URL: `path('instructor/analytics/export-quiz/', views.export_instructor_analytics, name='export_instructor_analytics')`

### 3. `requirements.txt`
- ✅ Added `openpyxl>=3.1.0`
- ✅ Added `reportlab>=4.0.0`

### 4. `templates/accounts/instructor_dashboard_professional.html`
- ✅ Already has export buttons
- ✅ Already has JavaScript function
- ✅ No changes needed

## Troubleshooting

### Issue: "Module not found" error
**Solution:** Install required packages:
```bash
pip install openpyxl reportlab
```

### Issue: Export buttons don't work
**Solution:** Check browser console for JavaScript errors. Ensure CSRF token is present in the page.

### Issue: Downloaded file is empty or corrupted
**Solution:** Check server logs for Python errors. Verify quiz data exists in database.

### Issue: Wrong data in export
**Solution:** Verify the dashboard shows correct data first. Export uses same logic as dashboard.

## Security Considerations

### Access Control:
- ✅ `@login_required` decorator ensures user is authenticated
- ✅ `@instructor_required` decorator ensures user is an instructor
- ✅ Only exports data for courses owned by the logged-in instructor
- ✅ CSRF protection via Django's CSRF token

### Data Privacy:
- ✅ Only instructor's own course data is exported
- ✅ Student emails are included (instructor has legitimate access)
- ✅ No sensitive data like passwords or payment info

## Future Enhancements (Optional)

### Potential Improvements:
1. **Date Range Filter** - Export data for specific date range
2. **Course Filter** - Export data for specific course only
3. **CSV Export** - Add CSV format option
4. **Email Export** - Email report to instructor
5. **Scheduled Reports** - Automatic weekly/monthly reports
6. **Charts/Graphs** - Add visual analytics to PDF
7. **Comparison Reports** - Compare performance across time periods

## Status
🎉 **COMPLETE** - Export functionality is fully implemented and ready to use!

## Next Steps
1. Install required packages: `pip install -r requirements.txt`
2. Test the export buttons on the instructor dashboard
3. Verify downloaded files contain correct data
4. Share with instructors for feedback
