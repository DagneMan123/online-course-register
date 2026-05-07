"""
Test script to verify dynamic question count calculation
"""

def calculate_question_count(description: str) -> int:
    """Calculate number of questions based on description length"""
    length = len(description.strip())
    
    if length < 100:
        return 1
    elif length <= 300:
        return 3
    else:
        return 5


# Test cases
test_cases = [
    {
        "description": "Introduction to PHP basics",
        "expected": 1,
        "label": "Short description"
    },
    {
        "description": "This lesson covers PHP variables, data types, operators, and control structures. You'll learn how to declare variables, use different data types like strings and integers, and implement if-else statements and loops.",
        "expected": 3,
        "label": "Medium description"
    },
    {
        "description": "This comprehensive lesson covers PHP fundamentals including variables, data types, operators, control structures, functions, and arrays. You'll learn how to declare and use variables, understand different data types such as strings, integers, floats, and booleans, work with arithmetic and logical operators, implement conditional statements like if-else and switch, create loops using for, while, and foreach, define and call functions with parameters and return values, and manipulate arrays using various built-in functions.",
        "expected": 5,
        "label": "Long description"
    }
]

print("=" * 70)
print("Testing Dynamic Question Count Calculation")
print("=" * 70)
print()

all_passed = True

for i, test in enumerate(test_cases, 1):
    desc = test["description"]
    expected = test["expected"]
    label = test["label"]
    
    length = len(desc.strip())
    result = calculate_question_count(desc)
    passed = result == expected
    
    status = "✅ PASS" if passed else "❌ FAIL"
    
    print(f"Test {i}: {label}")
    print(f"  Description length: {length} characters")
    print(f"  Expected questions: {expected}")
    print(f"  Actual questions:   {result}")
    print(f"  Status: {status}")
    print()
    
    if not passed:
        all_passed = False

print("=" * 70)
if all_passed:
    print("✅ All tests passed!")
else:
    print("❌ Some tests failed!")
print("=" * 70)
