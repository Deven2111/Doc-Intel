import re
import uuid

# Predefined skill list
SKILLS_LIST = ["Python", "Java", "C++", "C#", "JavaScript", "React", "Node.js", "Django", "Flask",
    "SQL", "MongoDB", "AWS", "Azure", "Docker", "Kubernetes", "Machine Learning", 
    "Deep Learning", "Data Analysis", "Pandas", "NumPy", "Git", "CI/CD"]

def extract_entities(text):
    entities = []

    # --- Email ---
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}', text)
    for e in emails:
        entities.append({"field": "Email", "value": e})

    # --- Phone ---
    phones = re.findall(r'(\+?\d{1,3}[- ]?)?\d{10}\b', text)
    for p in phones:
        entities.append({"field": "Phone", "value": p})

    # --- Name (heuristic: first non-empty line) ---
    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if line and not any(char.isdigit() for char in line) and "@" not in line:
            entities.append({"field": "Name", "value": line})
            break

    # --- Skills ---
    for skill in SKILLS_LIST:
        if re.search(r'\b' + re.escape(skill) + r'\b', text, re.I):
            entities.append({"field": "Skill", "value": skill})

    # --- Education ---
    education_keywords = ["Bachelor", "Master", "B.Tech", "M.Tech", "University", "College", "Degree"]
    for kw in education_keywords:
        matches = re.findall(r'.*' + kw + r'.*', text, re.I)
        for m in matches:
            entities.append({"field": "Education", "value": m.strip()})

    # --- Experience (heuristic) ---
    experience_keywords = ["Experience", "Work History", "Employment","Internship","Intern",]
    for kw in experience_keywords:
        # Find section containing keyword
        match = re.search(rf'{kw}[:\n](.*?)(?:\n\n|\Z)', text, re.I | re.S)
        if match:
            content = match.group(1).strip()
            entities.append({"field": "Experience", "value": content})

    return entities
