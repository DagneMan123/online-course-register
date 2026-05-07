# Template Fixes - Quick Reference Guide

## Common Django Template Issues & Solutions

### Issue 1: Django Variables in Inline Styles
❌ **Problem:**
```html
<div style="width: {{ variable }}%"></div>
```

✅ **Solution:**
```html
<div data-width="{{ variable }}" style="width: 0%"></div>
<script>
document.addEventListener('DOMContentLoaded', function() {
    const el = document.querySelector('[data-width]');
    el.style.width = el.getAttribute('data-width') + '%';
});
</script>
```

---

### Issue 2: Django Variables in JavaScript
❌ **Problem:**
```javascript
const id = {{ object.id }};
```

✅ **Solution:**
```javascript
const id = parseInt("{{ object.id }}");
```

---

### Issue 3: Django Loops in JavaScript
❌ **Problem:**
```javascript
{% for item in items %}
data['item_{{ item.id }}'] = 0;
{% endfor %}
```

✅ **Solution:**
```html
<div id="data" data-items="{% for item in items %}{{ item.id }}{% if not forloop.last %},{% endif %}{% endfor %}"></div>
<script>
const ids = document.getElementById('data').getAttribute('data-items').split(',');
ids.forEach(id => data['item_' + id] = 0);
</script>
```

---

### Issue 4: Django URLs in onclick
❌ **Problem:**
```html
<button onclick="window.location.href='{% url 'view_name' %}'">
```

✅ **Solution:**
```html
<button data-url="{% url 'view_name' %}" onclick="window.location.href=this.getAttribute('data-url')">
```

---

### Issue 5: Django Variables in onclick Functions
❌ **Problem:**
```html
<button onclick="deleteItem({{ item.id }}, '{{ item.name }}')">
```

✅ **Solution:**
```html
<button data-id="{{ item.id }}" data-name="{{ item.name }}" 
        onclick="deleteItem(this.getAttribute('data-id'), this.getAttribute('data-name'))">
```

---

### Issue 6: Conditional Inline Styles
❌ **Problem:**
```html
<div style="background: {% if active %}green{% else %}red{% endif %}">
```

✅ **Solution:**
```html
<div class="{% if active %}bg-active{% else %}bg-inactive{% endif %}">

<style>
.bg-active { background: green; }
.bg-inactive { background: red; }
</style>
```

---

## Best Practices

1. **Use Data Attributes**: Store Django variables in `data-*` attributes
2. **Initialize with JavaScript**: Read data attributes on page load
3. **Use CSS Classes**: Replace inline conditional styles with classes
4. **Quote Django Variables**: Always wrap in quotes when used in JavaScript
5. **Separate Concerns**: Keep HTML, CSS, and JavaScript separate

---

## Files Fixed in This Project

1. `lesson_view.html` - Progress bar width
2. `manage_quiz_questions.html` - Lesson ID in JavaScript
3. `take_quiz.html` - Question loop in JavaScript
4. `review_ai_quiz.html` - Conditional option styling
5. `quiz_analytics.html` - Progress bars and URL navigation
6. `my_reviews.html` - Delete confirmation parameters

---

## Quick Checklist

- [ ] No Django variables in inline `style` attributes
- [ ] No Django variables directly in `<script>` blocks
- [ ] No Django loops inside JavaScript
- [ ] No Django URLs in onclick without data attributes
- [ ] All conditional styles use CSS classes
- [ ] All JavaScript reads from data attributes

---

**Remember:** Django template tags are processed server-side, but linters analyze them as client-side code. Use data attributes as a bridge!
