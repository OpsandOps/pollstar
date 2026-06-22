"""
Seed script for the polls app.
Run with: python manage.py runscript seed_polls
"""
import datetime
import random

from django.utils import timezone

from polls.models import Choice, Question


def run():
    # Sample questions with varied publication dates
    questions_data = [
        {
            "question_text": "What is your favorite programming language?",
            "days_ago": 2,
            "choices": [
                {"text": "Python", "votes": 42},
                {"text": "JavaScript", "votes": 35},
                {"text": "Rust", "votes": 18},
                {"text": "Go", "votes": 12},
            ],
        },
        {
            "question_text": "Which database do you prefer?",
            "days_ago": 5,
            "choices": [
                {"text": "PostgreSQL", "votes": 28},
                {"text": "MySQL", "votes": 15},
                {"text": "SQLite", "votes": 22},
                {"text": "MongoDB", "votes": 9},
            ],
        },
        {
            "question_text": "What is your preferred web framework?",
            "days_ago": 1,
            "choices": [
                {"text": "Django", "votes": 50},
                {"text": "Flask", "votes": 20},
                {"text": "FastAPI", "votes": 30},
                {"text": "Express", "votes": 14},
            ],
        },
        {
            "question_text": "Do you prefer dark mode or light mode?",
            "days_ago": 0,
            "choices": [
                {"text": "Dark mode", "votes": 67},
                {"text": "Light mode", "votes": 23},
            ],
        },
        {
            "question_text": "Which version control hosting do you use?",
            "days_ago": 10,
            "choices": [
                {"text": "GitHub", "votes": 55},
                {"text": "GitLab", "votes": 20},
                {"text": "Bitbucket", "votes": 8},
                {"text": "Self-hosted", "votes": 5},
            ],
        },
        {
            "question_text": "What is your primary IDE?",
            "days_ago": 3,
            "choices": [
                {"text": "VS Code", "votes": 60},
                {"text": "PyCharm", "votes": 25},
                {"text": "Vim/Neovim", "votes": 15},
                {"text": "Cursor", "votes": 30},
            ],
        },
    ]

    for data in questions_data:
        pub_date = timezone.now() - datetime.timedelta(days=data["days_ago"])
        question, created = Question.objects.get_or_create(
            question_text=data["question_text"],
            defaults={"pub_date": pub_date},
        )
        if created:
            for choice_data in data["choices"]:
                Choice.objects.create(
                    question=question,
                    choice_text=choice_data["text"],
                    votes=choice_data["votes"],
                )
            print(f"  Created: {question.question_text} ({len(data['choices'])} choices)")
        else:
            print(f"  Skipped (already exists): {question.question_text}")

    total_questions = Question.objects.count()
    total_choices = Choice.objects.count()
    print(f"\nDone! Database now has {total_questions} questions and {total_choices} choices.")
