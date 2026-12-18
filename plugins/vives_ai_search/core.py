"""Integrate the search page and Qwen endpoint into InvenTree."""

from django.urls import path
from part.models import Part
from plugin import InvenTreePlugin
from plugin.mixins import UrlsMixin, UserInterfaceMixin
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from users.permissions import check_user_permission

from .qwen import search_terms


def can_search(user):
    return user.is_authenticated and check_user_permission(user, Part, 'view')


class CanSearchParts(BasePermission):
    def has_permission(self, request, view):
        return can_search(request.user)


class SearchThrottle(UserRateThrottle):
    scope = 'vives_ai_search'
    rate = '12/min'


@api_view(['POST'])
@permission_classes([CanSearchParts])
@throttle_classes([SearchThrottle])
def expand_query(request):
    query = request.data.get('query') if isinstance(request.data, dict) else None
    if not isinstance(query, str) or not query.strip() or len(query) > 250:
        return Response({'detail': 'Voer een zoekvraag van maximaal 250 tekens in.'}, status=400)
    terms, status = search_terms(query.strip())
    return Response({'terms': terms, 'status': status})


class VivesAISearch(UrlsMixin, UserInterfaceMixin, InvenTreePlugin):
    NAME = 'VivesAISearch'
    TITLE = 'VIVES AI zoeken'
    SLUG = 'vives-ai-search'
    VERSION = '0.1.0'
    DESCRIPTION = 'Zoek InvenTree-onderdelen met hulp van Qwen.'

    def setup_urls(self):
        return [path('expand/', expand_query, name='expand')]

    def get_ui_navigation_items(self, request, context, **kwargs):
        if not can_search(request.user):
            return []
        return [{
            'key': 'vives-ai-search-nav',
            'title': 'AI zoeken',
            'icon': 'ti:search',
            'options': {'url': f'plugin/{self.slug}/search'},
        }]

    def get_ui_routes(self, request, context, **kwargs):
        if not can_search(request.user):
            return []
        return [{
            'key': 'vives-ai-search-page',
            'title': 'AI zoeken',
            'source': self.plugin_static_file('search.js:renderSearch'),
            'options': {'path': 'search'},
        }]
