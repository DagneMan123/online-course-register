# Quiz Drill-down PDF Export Feature

## Overview
This feature allows instructors to export detailed quiz performance reports for individual students as professional PDF documents.

## Features

### 📄 PDF Report Contents
1. **Student Information**
   - Student name and email
   - Course title
   - Report generation timestamp
   - Total quizzes taken

2. **Quiz Performance Summary** (for each quiz)
   - Lesson title and order
   - Best score percentage
   - Pass/Fail status
   - Correct vs. wrong answer counts
   - Total questions
   - Number of attempts

3. **Question-by-Question Analysis**
   - Question text
   - Student's selected answer
   - Correct answer (if student was wrong)
   - Visual indicators (✓ for correct, ✗ for wrong)
   - Color-coded backgrounds (green for correct, red for wrong)

4. **Attempt Timestamp**
   - Date and time of best attempt

## Implementation Details

### Backend (Django View)

**File:** `accounts/views.py`

**Function:** `export_quiz_drilldown_pdf(request, student_id, course_id)`

**Key Features:**
- Verifies instructor owns the course
- Fetches all quiz attempts for the student
- Groups attempts by quiz and selects best score
- Generates professional PDF using ReportLab
- Uses custom styling with brand colors (#667eea, #1e293b, #64748b)
- Includes proper table formatting and page breaks

**Security:**
- `@login_required` decorator
- `@instructor_required` decorator
- Verifies course ownership before generating report

### URL Configuration

**File:** `accounts/urls.py`

```python
path('instructor/analytics/quiz-drilldown/<int:student_id>/<int:course_id>/export-pdf/', 
     views.export_quiz_drilldown_pdf, 
     name='export_quiz_drilldown_pdf'),
```

### Frontend (Template)

**File:** `templates/accounts/instructor/quiz_drilldown.html`

**Button Location:** Header section, next to "Back to Analytics" button

**Button Code:**
```html
{% if quiz_performance %}
    <a href="{% url 'export_quiz_drilldown_pdf' student.id course.id %}" 
       class="btn btn-danger me-2" 
       title="Export as PDF">
        <i class="bi bi-file-pdf"></i> Export PDF
    </a>
{% endif %}
```

**Conditional Display:** Button only shows if student has taken quizzes

## PDF Styling

### Color Scheme
- **Primary Brand Color:** #667eea (Purple/Blue)
- **Heading Color:** #1e293b (Dark Slate)
- **Subtext Color:** #64748b (Gray)
- **Success Color:** #22c55e (Green) - for passed/correct
- **Error Color:** #ef4444 (Red) - for failed/wrong
- **Background Colors:**
  - Correct answers: #d4edda (Light Green)
  - Wrong answers: #f8d7da (Light Red)
  - Table headers: #667eea (Brand Purple)
  - Neutral backgrounds: #f8fafc (Light Gray)

### Typography
- **Title:** Helvetica-Bold, 24pt
- **Headings:** Helvetica-Bold, 16pt
- **Subheadings:** Helvetica-Bold, 12pt
- **Body Text:** Helvetica, 10pt
- **Small Text:** Helvetica, 8-9pt

### Layout
- **Page Size:** Letter (8.5" x 11")
- **Margins:** 0.5 inch top and bottom
- **Tables:** Grid borders with proper padding
- **Spacing:** Consistent use of Spacer elements
- **Page Breaks:** Between different quizzes

## Usage Instructions

### For Instructors

1. **Navigate to Analytics Dashboard**
   - Go to Instructor Dashboard
   - Click "Analytics" in the navigation

2. **View Student Quiz Performance**
   - Find the student in the quiz performance table
   - Click "View Details" or the drill-down link

3. **Export PDF Report**
   - On the quiz drill-down page, click "Export PDF" button
   - PDF will automatically download with filename format:
     `Quiz_Report_[StudentName]_[CourseName].pdf`

4. **Review PDF Contents**
   - Open the downloaded PDF
   - Review comprehensive quiz performance data
   - Share with student or keep for records

### For Developers

**To Test:**
```bash
# Ensure ReportLab is installed
pip install reportlab>=4.0.0

# Run the development server
python manage.py runserver

# Navigate to:
# /instructor/analytics/quiz-drilldown/<student_id>/<course_id>/
# Click "Export PDF" button
```

**To Customize PDF Styling:**
1. Edit `export_quiz_drilldown_pdf()` function in `accounts/views.py`
2. Modify `ParagraphStyle` definitions for typography
3. Adjust `TableStyle` definitions for table appearance
4. Change color values using `colors.HexColor('#xxxxxx')`

## Dependencies

**Required Package:**
```
reportlab>=4.0.0
```

**Already included in:** `requirements.txt`

**Import Statements:**
```python
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
```

## File Structure

```
accounts/
├── views.py                          # Contains export_quiz_drilldown_pdf()
└── urls.py                           # URL routing for PDF export

templates/
└── accounts/
    └── instructor/
        └── quiz_drilldown.html       # Template with Export PDF button

requirements.txt                       # Contains reportlab dependency
```

## Error Handling

The view includes proper error handling:
- **404 Error:** If course doesn't exist or doesn't belong to instructor
- **404 Error:** If student doesn't exist
- **Empty Data:** Generates PDF with "No quiz attempts found" message
- **Permission Denied:** Only instructors can access this feature

## Performance Considerations

1. **Database Optimization:**
   - Uses `select_related()` for quiz and lesson data
   - Uses `prefetch_related()` for question options
   - Minimizes database queries

2. **PDF Generation:**
   - Generates PDF in memory (no file system writes)
   - Streams directly to HTTP response
   - Efficient for reports up to 50+ pages

3. **Caching:**
   - No caching implemented (reports should be fresh)
   - Consider adding caching for very large reports if needed

## Future Enhancements

Potential improvements:
1. **Batch Export:** Export multiple students at once
2. **Email Delivery:** Send PDF directly to student's email
3. **Custom Branding:** Allow instructors to add logo/branding
4. **Chart Integration:** Add performance graphs and charts
5. **Comparison Reports:** Compare student performance across courses
6. **Excel Export:** Alternative format option
7. **Print Optimization:** Add print-friendly CSS version

## Troubleshooting

### Common Issues

**Issue:** "No module named 'reportlab'"
**Solution:** 
```bash
pip install reportlab
```

**Issue:** PDF downloads but is corrupted
**Solution:** Check that no print statements or logging is writing to stdout during PDF generation

**Issue:** Button doesn't appear
**Solution:** Verify student has taken at least one quiz in the course

**Issue:** 404 Error when clicking button
**Solution:** Check URL pattern in `accounts/urls.py` matches the template URL tag

## Testing Checklist

- [ ] PDF downloads successfully
- [ ] Filename includes student name and course title
- [ ] Student information displays correctly
- [ ] All quizzes are included in report
- [ ] Question-by-question analysis is accurate
- [ ] Correct/wrong answers are color-coded properly
- [ ] Pass/fail status is correct
- [ ] Timestamps are formatted correctly
- [ ] Page breaks work between quizzes
- [ ] PDF opens without errors in Adobe Reader
- [ ] Button only shows when quiz data exists
- [ ] Only course instructor can export (security)

## Support

For issues or questions:
1. Check Django logs for error messages
2. Verify ReportLab is installed correctly
3. Test with a student who has completed quizzes
4. Review the view function for any exceptions

---

**Last Updated:** May 7, 2026
**Feature Version:** 1.0
**Status:** ✅ Complete and Ready for Production
