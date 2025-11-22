# your_app/templatetags/dict_extras.py
from django import template
from ..views import _serialize_question,_get_avatar_url
register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter
def serialize_question(question, request_user):
    return _serialize_question(question, request_user)

@register.filter
def avatar_url(user):
    return _get_avatar_url(user)