def language_context(request):
    return {
        'current_language': request.session.get('language', 'fr')
    }
