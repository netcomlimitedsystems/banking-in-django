from django.contrib import admin
from .models import CEOProfile

@admin.register(CEOProfile)
class CEOProfileAdmin(admin.ModelAdmin):
    list_display = ['name', 'title', 'is_active', 'created_at']
    list_editable = ['is_active']
    readonly_fields = ['created_at', 'updated_at']
    
    def has_add_permission(self, request):
        # Allow only one CEO profile
        if CEOProfile.objects.count() >= 1:
            return False
        return True

