# your_app/context_processors.py
from .models import Answer

def notifications_processor(request):
    if request.user.is_authenticated:
        user = request.user
        user_answers = Answer.objects.filter(
            question__user=user
        ).order_by('-created_at')

        notifications = [{
            "id": ans.id,
            "type": "answer",
            "title": "New Answer to Your Question",
            "message": ans.answer_text,
            "question": ans.question.question_text,
            "created_at": ans.created_at,
        } for ans in user_answers]

        return {"notifications": notifications}
    return {"notifications": []}
