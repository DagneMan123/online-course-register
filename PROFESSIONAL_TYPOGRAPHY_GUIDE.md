# Professional Typography Guide - EduFlow Dashboard

## Overview
Typography settings to match professional SaaS platforms with clean, readable fonts and consistent sizing.

---

## 🎨 Font Specifications

### Base Font
```css
Font Family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif
Base Size: 0.9375rem (15px)
Line Height: 1.6
Font Weight: 400 (Regular)
```

### Font Smoothing
```css
-webkit-font-smoothing: antialiased;
-moz-osx-font-smoothing: grayscale;
```

---

## 📏 Typography Scale

### Headings

**H1 - Page Title**
```css
Font Size: 1.75rem (28px)
Font Weight: 700 (Bold)
Letter Spacing: -0.02em
Line Height: 1.3
Color: #1e293b
```
Example: "Instructor Dashboard"

**H2 - Section Title**
```css
Font Size: 1.375rem (22px)
Font Weight: 600 (Semibold)
Letter Spacing: -0.01em
Line Height: 1.3
Color: #1e293b
```
Example: "Professional Quiz Analytics"

**H3 - Card Title**
```css
Font Size: 1.125rem (18px)
Font Weight: 600 (Semibold)
Letter Spacing: -0.01em
Line Height: 1.3
Color: #1e293b
```
Example: "Quiz Performance (Best Scores)"

**H4 - Subsection**
```css
Font Size: 1rem (16px)
Font Weight: 600 (Semibold)
Color: #1e293b
```

**H5 - Small Heading**
```css
Font Size: 0.9375rem (15px)
Font Weight: 600 (Semibold)
Color: #1e293b
```
Example: Card headers in tables

**H6 - Tiny Heading**
```css
Font Size: 0.875rem (14px)
Font Weight: 600 (Semibold)
Color: #1e293b
```

---

## 📊 Stats & Numbers

### Large Stats (Analytics Cards)
```css
Font Size: 2rem (32px)
Font Weight: 700 (Bold)
Line Height: 1
Color: #1e293b
```
Example: "4" (Active Courses), "80.0%" (Average Score)

### Stat Labels
```css
Font Size: 0.875rem (14px)
Font Weight: 500 (Medium)
Color: #64748b
Text Transform: none
```
Example: "Total Students", "Active Courses"

### Stat Sublabels
```css
Font Size: 0.8125rem (13px)
Font Weight: 400 (Regular)
Color: #94a3b8
```
Example: "1 Active learners", "No reviews yet"

---

## 📝 Body Text

### Regular Paragraph
```css
Font Size: 0.9375rem (15px)
Font Weight: 400 (Regular)
Line Height: 1.6
Color: #64748b
```

### Subtitle/Description
```css
Font Size: 0.875rem (14px)
Font Weight: 400 (Regular)
Line Height: 1.5
Color: #64748b
```
Example: "Welcome back, dagne! Here's your teaching overview."

### Muted Text
```css
Font Size: 0.875rem (14px)
Font Weight: 400 (Regular)
Color: #64748b
Opacity: 1 (no opacity)
```

### Small Text
```css
Font Size: 0.8125rem (13px)
Font Weight: 400 (Regular)
Color: #64748b
```
Example: Helper text, timestamps

---

## 🔘 Buttons

### Button Text
```css
Font Size: 0.9375rem (15px)
Font Weight: 500 (Medium)
Letter Spacing: 0
```
Example: "Create New Course", "View All Results"

### Small Button
```css
Font Size: 0.875rem (14px)
Font Weight: 500 (Medium)
```

---

## 📋 Tables

### Table Headers
```css
Font Size: 0.8125rem (13px)
Font Weight: 600 (Semibold)
Letter Spacing: 0
Text Transform: none
Color: #1e293b
```

### Table Body
```css
Font Size: 0.875rem (14px)
Font Weight: 400 (Regular)
Color: #64748b
```

### Table Strong Text
```css
Font Weight: 600 (Semibold)
Color: #1e293b
```
Example: Student names, course titles

---

## 🏷️ Badges

### Badge Text
```css
Font Size: 0.8125rem (13px)
Font Weight: 600 (Semibold)
Letter Spacing: 0.025em
```

---

## 🎯 Professional Examples

### Dashboard Header
```html
<h1 style="font-size: 1.75rem; font-weight: 700; color: #1e293b;">
    Instructor Dashboard
</h1>
<p style="font-size: 0.875rem; font-weight: 400; color: #64748b;">
    Welcome back, dagne! Here's your teaching overview.
</p>
```

### Analytics Card
```html
<div class="card text-center">
    <div class="card-body">
        <i class="bi bi-people" style="font-size: 2rem; color: #667eea;"></i>
        <h3 style="font-size: 2rem; font-weight: 700; color: #1e293b; margin: 0.75rem 0 0.5rem 0;">
            4
        </h3>
        <p style="font-size: 0.875rem; font-weight: 500; color: #64748b; margin-bottom: 0.25rem;">
            Active Courses
        </p>
        <small style="font-size: 0.8125rem; font-weight: 400; color: #94a3b8;">
            Published
        </small>
    </div>
</div>
```

### Section Header
```html
<h2 style="font-size: 1.375rem; font-weight: 600; color: #1e293b;">
    <i class="bi bi-bar-chart"></i> Professional Quiz Analytics
</h2>
```

### Table Row
```html
<tr>
    <td>
        <strong style="font-weight: 600; color: #1e293b;">dagne aydenfu</strong><br>
        <small style="font-size: 0.8125rem; color: #64748b;">abebe@gmail.com</small>
    </td>
    <td style="font-size: 0.875rem; color: #64748b;">
        UI/UX Design Essentials: Figma to Web
    </td>
</tr>
```

---

## 🎨 Color Palette

### Text Colors
```css
Primary Heading: #1e293b (Dark Slate)
Body Text: #64748b (Slate Gray)
Muted Text: #94a3b8 (Light Slate)
Link Text: #667eea (Brand Purple)
```

### Background Colors
```css
Page Background: #f8fafc (Very Light Gray)
Card Background: #ffffff (White)
Hover Background: #f8fafc (Very Light Gray)
```

---

## 📐 Spacing & Layout

### Heading Margins
```css
h1: margin-bottom: 0.5rem
h2: margin-bottom: 0.75rem
h3: margin-bottom: 0.5rem
p: margin-bottom: 1rem
```

### Card Padding
```css
Card Body: 1.5rem (24px)
Card Header: 1.25rem 1.5rem (20px 24px)
Analytics Card: 2rem 1.5rem (32px 24px)
```

---

## ✅ Professional Typography Checklist

- [ ] Inter font loaded and applied globally
- [ ] Consistent font weights (400, 500, 600, 700)
- [ ] Proper font sizes for hierarchy
- [ ] Readable line heights (1.3-1.6)
- [ ] Consistent letter spacing
- [ ] No text transform on headings
- [ ] Proper color contrast (WCAG AA)
- [ ] Smooth font rendering
- [ ] Responsive font sizes
- [ ] Consistent spacing

---

## 🔧 CSS Classes to Use

### Utility Classes
```css
.stat-number { font-size: 2rem; font-weight: 700; }
.stat-label { font-size: 0.875rem; font-weight: 500; color: #64748b; }
.subtitle { font-size: 0.875rem; font-weight: 400; color: #64748b; }
.section-heading { font-size: 1.125rem; font-weight: 600; }
```

---

## 📱 Responsive Typography

### Mobile (< 768px)
```css
h1 { font-size: 1.5rem; }
h2 { font-size: 1.25rem; }
h3 { font-size: 1.125rem; }
.stat-number { font-size: 1.75rem; }
```

---

## 🎯 Key Differences from Before

### Before (Too Heavy)
- H1: 2rem, weight 800
- H2: 1.5rem, weight 700
- Stats: 2.5rem, weight 800, gradient text
- Letter spacing: -0.02em (too tight)

### After (Professional)
- H1: 1.75rem, weight 700
- H2: 1.375rem, weight 600
- Stats: 2rem, weight 700, solid color
- Letter spacing: -0.01em (balanced)

---

## 💡 Best Practices

1. **Use Consistent Weights**
   - Regular: 400
   - Medium: 500
   - Semibold: 600
   - Bold: 700

2. **Maintain Hierarchy**
   - Larger = More important
   - Bolder = More emphasis
   - Darker = More prominent

3. **Readable Line Heights**
   - Headings: 1.2-1.3
   - Body text: 1.5-1.6
   - Stats: 1 (tight)

4. **Proper Contrast**
   - Headings: #1e293b (dark)
   - Body: #64748b (medium)
   - Muted: #94a3b8 (light)

5. **No Excessive Styling**
   - Avoid text-transform: uppercase
   - Minimal letter-spacing
   - No gradient text on body content
   - Clean, simple, professional

---

**Version:** 1.0  
**Last Updated:** May 7, 2026  
**Status:** ✅ Professional Typography Applied

**Your dashboard now has professional, consistent typography!** ✨
