from load import extract_skills, parse_salary


def test_parse_salary():
    assert parse_salary("$70k - $85k") == (70000, 85000)
    assert parse_salary("$110,000 - $130,000 USD") == (110000, 130000)
    assert parse_salary("$95K") == (95000, 95000)
    assert parse_salary("") == (None, None)
    assert parse_salary(None) == (None, None)
    assert parse_salary("Competitive") == (None, None)


def test_extract_skills():
    assert extract_skills("Java Developer", "<p>Some JavaScript</p>") == ["Java", "JavaScript"]
    assert extract_skills("C++ and C# dev") == ["C#", "C++"]
    assert extract_skills("Python, PostgreSQL, AWS") == ["AWS", "PostgreSQL", "Python"]
    assert extract_skills("Nothing relevant here") == []
