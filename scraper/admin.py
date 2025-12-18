from django.contrib import admin
from .models import ScrapingSession, Company


@admin.register(ScrapingSession)
class ScrapingSessionAdmin(admin.ModelAdmin):
    list_display = ['url', 'status', 'total_companies', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['url']


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'email', 'phone', 'session']
    list_filter = ['category', 'session']
    search_fields = ['name', 'email', 'phone']

