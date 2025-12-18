from django.db import models
from django.utils import timezone


class ScrapingSession(models.Model):
    """Modèle pour stocker les sessions de scraping"""
    url = models.URLField(max_length=500, verbose_name="URL de l'annuaire")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'En attente'),
            ('processing', 'En cours'),
            ('completed', 'Terminé'),
            ('failed', 'Échoué'),
        ],
        default='pending',
        verbose_name="Statut"
    )
    total_companies = models.IntegerField(default=0, verbose_name="Nombre total d'entreprises")
    excel_file = models.FileField(upload_to='excel_files/', null=True, blank=True, verbose_name="Fichier Excel")
    error_message = models.TextField(blank=True, null=True, verbose_name="Message d'erreur")

    class Meta:
        verbose_name = "Session de scraping"
        verbose_name_plural = "Sessions de scraping"
        ordering = ['-created_at']

    def __str__(self):
        return f"Scraping de {self.url} - {self.status}"


class Company(models.Model):
    """Modèle pour stocker les données d'entreprise"""
    session = models.ForeignKey(ScrapingSession, on_delete=models.CASCADE, related_name='companies')
    name = models.CharField(max_length=255, verbose_name="Nom de l'entreprise")
    category = models.CharField(max_length=255, blank=True, null=True, verbose_name="Catégorie/Secteur")
    email = models.EmailField(blank=True, null=True, verbose_name="Email")
    phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="Téléphone")
    website = models.URLField(max_length=500, blank=True, null=True, verbose_name="Site web")
    location = models.CharField(max_length=255, blank=True, null=True, verbose_name="Localisation")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        verbose_name = "Entreprise"
        verbose_name_plural = "Entreprises"
        ordering = ['name']

    def __str__(self):
        return self.name

