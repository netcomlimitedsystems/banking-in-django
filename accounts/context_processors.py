from .models import CEOProfile

def ceo_profile(request):
    try:
        ceo = CEOProfile.objects.filter(is_active=True).first()
        return {'ceo_profile': ceo}
    except CEOProfile.DoesNotExist:
        return {'ceo_profile': None}