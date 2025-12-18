from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.files.base import ContentFile
from django.utils import timezone
import json
import threading
from .models import ScrapingSession, Company
from .ai_agent import ScrapingAIAgent
from .excel_generator import generate_excel_file
import os


def index(request):
    """Page d'accueil avec formulaire de scraping"""
    sessions = ScrapingSession.objects.all()[:10]  # Dernières 10 sessions
    return render(request, 'scraper/index.html', {'sessions': sessions})


@require_http_methods(["POST"])
def start_scraping(request):
    """Démarre le processus de scraping"""
    url = request.POST.get('url', '').strip()
    
    if not url:
        return JsonResponse({'error': 'URL requise'}, status=400)
    
    # Valider l'URL
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    # Créer une nouvelle session
    session = ScrapingSession.objects.create(
        url=url,
        status='pending'
    )
    
    # Démarrer le scraping en arrière-plan
    thread = threading.Thread(target=scrape_in_background, args=(session.id,))
    thread.daemon = True
    thread.start()
    
    return JsonResponse({
        'success': True,
        'session_id': session.id,
        'message': 'Scraping démarré'
    })


def scrape_in_background(session_id):
    """Fonction pour scraper en arrière-plan"""
    try:
        session = ScrapingSession.objects.get(id=session_id)
    except ScrapingSession.DoesNotExist:
        return
    
    agent = ScrapingAIAgent()
    
    try:
        session.status = 'processing'
        session.save()
        
        # Scraper les entreprises
        companies_data = agent.scrape_paginated(session.url, max_pages=10)
        
        if not companies_data:
            session.status = 'failed'
            session.error_message = "Aucune entreprise trouvée. Vérifiez que l'URL est correcte et que le site est accessible."
            session.save()
            return
        
        # Sauvegarder les entreprises
        for company_data in companies_data:
            try:
                Company.objects.create(
                    session=session,
                    name=company_data.get('name', '')[:255] if company_data.get('name') else '',
                    category=company_data.get('category', '')[:255] if company_data.get('category') else '',
                    email=company_data.get('email', '')[:254] if company_data.get('email') else '',
                    phone=company_data.get('phone', '')[:50] if company_data.get('phone') else '',
                    website=company_data.get('website', '')[:500] if company_data.get('website') else '',
                    location=company_data.get('location', '')[:255] if company_data.get('location') else '',
                )
            except Exception as e:
                # Continuer même si une entreprise échoue
                print(f"Erreur lors de la sauvegarde d'une entreprise: {e}")
                continue
        
        session.total_companies = len(companies_data)
        
        # Générer le fichier Excel
        try:
            excel_file = generate_excel_file(session)
            if excel_file:
                session.excel_file.save(
                    f'scraping_{session.id}.xlsx',
                    ContentFile(excel_file),
                    save=True
                )
        except Exception as e:
            print(f"Erreur lors de la génération du fichier Excel: {e}")
            # Ne pas échouer la session si l'Excel échoue
        
        session.status = 'completed'
        session.save()
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        session.status = 'failed'
        session.error_message = f"{str(e)}\n\nTraceback:\n{error_trace[:500]}"
        session.save()


def check_status(request, session_id):
    """Vérifie le statut d'une session de scraping"""
    session = get_object_or_404(ScrapingSession, id=session_id)
    
    return JsonResponse({
        'status': session.status,
        'total_companies': session.total_companies,
        'has_file': bool(session.excel_file),
        'error': session.error_message
    })


def download_excel(request, session_id):
    """Télécharge le fichier Excel"""
    session = get_object_or_404(ScrapingSession, id=session_id)
    
    if not session.excel_file:
        return HttpResponse("Fichier Excel non disponible", status=404)
    
    response = HttpResponse(
        session.excel_file.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="scraping_{session.id}.xlsx"'
    return response


def session_detail(request, session_id):
    """Affiche les détails d'une session"""
    session = get_object_or_404(ScrapingSession, id=session_id)
    companies = session.companies.all()
    
    return render(request, 'scraper/session_detail.html', {
        'session': session,
        'companies': companies
    })

