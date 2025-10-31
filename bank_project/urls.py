from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', TemplateView.as_view(template_name='landing.html'), name='landing'),
    path('accounts/', include(('accounts.urls', 'accounts'), namespace='accounts')),
    path('transactions/', include(('transactions.urls', 'transactions'), namespace='transactions')),
    path('api/', include(('api.urls', 'api'), namespace='api')),
]
 
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Admin site customization
admin.site.site_header = "SecureBank Administration"
admin.site.site_title = "SecureBank Admin Portal"
admin.site.index_title = "Welcome to SecureBank Administration"