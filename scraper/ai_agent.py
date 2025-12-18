"""
Agent IA pour analyser et extraire intelligemment les données d'entreprises
"""
import re
from bs4 import BeautifulSoup
from typing import Dict, List, Optional
import requests


class ScrapingAIAgent:
    """Agent IA intelligent pour le scraping d'annuaires d'entreprises"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Récupère le contenu d'une page web"""
        try:
            # Gérer les URLs relatives
            if not url.startswith('http'):
                from urllib.parse import urljoin
                url = urljoin('http://', url)
            
            response = requests.get(url, headers=self.headers, timeout=30, allow_redirects=True)
            response.raise_for_status()
            
            # Détecter l'encodage
            if response.encoding:
                return BeautifulSoup(response.content, 'html.parser', from_encoding=response.encoding)
            else:
                return BeautifulSoup(response.content, 'html.parser')
        except requests.exceptions.RequestException as e:
            print(f"Erreur lors de la récupération de la page {url}: {e}")
            return None
        except Exception as e:
            print(f"Erreur inattendue lors de la récupération de la page {url}: {e}")
            return None
    
    def detect_company_containers(self, soup: BeautifulSoup) -> List:
        """Détecte intelligemment les conteneurs d'entreprises"""
        containers = []
        
        # Recherche par classes communes (plus spécifiques)
        common_classes = [
            'company', 'business', 'listing', 'card', 'item', 'entry',
            'entreprise', 'societe', 'firme', 'organisme', 'result',
            'profile', 'directory-entry', 'business-card', 'listing-item'
        ]
        
        for class_name in common_classes:
            # Recherche par classe exacte
            found = soup.find_all(class_=re.compile(rf'\b{class_name}\b', re.I))
            if found:
                containers.extend(found)
        
        # Recherche par structure de liste (ul/li avec entreprises)
        list_items = soup.find_all('li')
        for li in list_items:
            text = li.get_text().lower()
            # Si l'élément contient des indices d'entreprise
            if any(keyword in text for keyword in ['email', 'téléphone', 'phone', 'adresse', 'address', 'site', 'www']):
                if len(li.find_all(['a', 'span', 'p', 'div'])) >= 2:
                    containers.append(li)
        
        # Recherche par structure (divs/articles avec plusieurs éléments d'info)
        for tag in ['div', 'article', 'section']:
            elements = soup.find_all(tag)
            for elem in elements:
                text = elem.get_text().lower()
                # Si l'élément contient plusieurs indices d'entreprise
                indicators = sum(1 for keyword in ['email', 'téléphone', 'phone', 'adresse', 'address', 'site', 'www', '@'] if keyword in text)
                if indicators >= 2:  # Au moins 2 indicateurs
                    child_elements = len(elem.find_all(['a', 'span', 'p', 'div', 'h1', 'h2', 'h3', 'h4']))
                    if child_elements >= 3:  # Au moins 3 éléments enfants
                        containers.append(elem)
        
        # Recherche par attributs data
        data_containers = soup.find_all(attrs={'data-company': True}) + \
                         soup.find_all(attrs={'data-business': True}) + \
                         soup.find_all(attrs={'data-listing': True})
        containers.extend(data_containers)
        
        # Dédupliquer en utilisant une clé basée sur le contenu
        seen = set()
        unique_containers = []
        for container in containers:
            # Créer une clé basée sur le texte principal (premiers 100 caractères)
            text_key = container.get_text()[:100].strip().lower()
            if text_key and text_key not in seen and len(text_key) > 10:
                seen.add(text_key)
                unique_containers.append(container)
        
        # Trier par pertinence (conteneurs avec plus d'informations)
        def container_score(container):
            text = container.get_text().lower()
            score = 0
            if any(word in text for word in ['email', '@']):
                score += 2
            if any(word in text for word in ['téléphone', 'phone', 'tel']):
                score += 2
            if any(word in text for word in ['adresse', 'address', 'location']):
                score += 1
            if any(word in text for word in ['site', 'www', 'http']):
                score += 1
            return score
        
        unique_containers.sort(key=container_score, reverse=True)
        
        return unique_containers[:200]  # Augmenter la limite
    
    def extract_company_name(self, container) -> Optional[str]:
        """Extrait le nom de l'entreprise"""
        # Recherche dans les titres
        for tag in ['h1', 'h2', 'h3', 'h4', 'title']:
            title = container.find(tag)
            if title and title.get_text().strip():
                text = title.get_text().strip()
                if len(text) > 2 and len(text) < 200:
                    return text
        
        # Recherche dans les liens avec texte significatif
        links = container.find_all('a')
        for link in links:
            text = link.get_text().strip()
            if text and len(text) > 2 and len(text) < 200:
                # Éviter les liens de navigation
                if not any(word in text.lower() for word in ['accueil', 'contact', 'à propos', 'home', 'about']):
                    return text
        
        # Recherche dans les spans/divs avec classes significatives
        for selector in ['name', 'title', 'company-name', 'nom']:
            elem = container.find(class_=re.compile(selector, re.I))
            if elem and elem.get_text().strip():
                return elem.get_text().strip()
        
        return None
    
    def extract_email(self, container) -> Optional[str]:
        """Extrait l'email"""
        # Recherche directe dans le texte
        text = container.get_text()
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            return emails[0]
        
        # Recherche dans les liens mailto
        mailto = container.find('a', href=re.compile(r'^mailto:', re.I))
        if mailto:
            email = mailto.get('href', '').replace('mailto:', '')
            return email.strip()
        
        return None
    
    def extract_phone(self, container) -> Optional[str]:
        """Extrait le numéro de téléphone"""
        text = container.get_text()
        
        # Patterns pour numéros français
        patterns = [
            r'0[1-9](?:[.\s-]?[0-9]{2}){4}',  # Format français standard
            r'\+33[1-9](?:[.\s-]?[0-9]{2}){4}',  # Format international
            r'\(\d{2}\)\s?\d{2}\s?\d{2}\s?\d{2}\s?\d{2}',  # Format avec parenthèses
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            if matches:
                phone = matches[0].strip()
                # Nettoyer le numéro
                phone = re.sub(r'[.\s-]', '', phone)
                if len(phone) >= 10:
                    return phone
        
        # Recherche dans les liens tel:
        tel_link = container.find('a', href=re.compile(r'^tel:', re.I))
        if tel_link:
            phone = tel_link.get('href', '').replace('tel:', '').strip()
            return phone
        
        return None
    
    def extract_website(self, container) -> Optional[str]:
        """Extrait l'URL du site web"""
        # Recherche dans les liens
        links = container.find_all('a', href=True)
        for link in links:
            href = link.get('href', '')
            link_text = link.get_text().lower()
            
            # Éviter les liens sociaux et de navigation
            social_domains = ['facebook', 'twitter', 'linkedin', 'instagram', 'youtube', 
                            'pinterest', 'tiktok', 'snapchat', 'whatsapp']
            nav_keywords = ['accueil', 'home', 'contact', 'à propos', 'about', 'mentions légales']
            
            if any(keyword in link_text for keyword in nav_keywords):
                continue
                
            # Chercher les liens externes
            if href.startswith('http'):
                if not any(domain in href.lower() for domain in social_domains):
                    return href
            
            # Gérer les liens relatifs qui pourraient être des sites web
            if href.startswith('//'):
                return 'https:' + href
            elif href.startswith('/') and len(href) > 1:
                # Ignorer les liens internes courts
                continue
        
        # Recherche dans le texte pour des URLs
        text = container.get_text()
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+[^\s<>"{}|\\^`\[\].,;!?]'
        urls = re.findall(url_pattern, text)
        for url in urls:
            if not any(domain in url.lower() for domain in ['facebook', 'twitter', 'linkedin', 'instagram', 'youtube']):
                return url
        
        return None
    
    def extract_location(self, container) -> Optional[str]:
        """Extrait la localisation"""
        text = container.get_text()
        
        # Recherche de patterns d'adresse
        location_keywords = ['adresse', 'address', 'rue', 'street', 'avenue', 'ville', 'city', 'code postal', 'postal']
        
        for keyword in location_keywords:
            # Chercher après le mot-clé
            pattern = rf'{keyword}[:\s]+([^\n\r]{10,100})'
            match = re.search(pattern, text, re.I)
            if match:
                location = match.group(1).strip()
                # Nettoyer
                location = re.sub(r'\s+', ' ', location)
                if len(location) > 5:
                    return location[:200]
        
        # Recherche dans les éléments avec classes d'adresse
        for selector in ['address', 'location', 'adresse', 'ville', 'city']:
            elem = container.find(class_=re.compile(selector, re.I))
            if elem and elem.get_text().strip():
                return elem.get_text().strip()[:200]
        
        return None
    
    def extract_category(self, container, soup: BeautifulSoup) -> Optional[str]:
        """Extrait la catégorie/secteur"""
        # Recherche dans les métadonnées
        category_elem = container.find(class_=re.compile(r'category|sector|secteur|categorie', re.I))
        if category_elem:
            return category_elem.get_text().strip()
        
        # Recherche dans les breadcrumbs
        breadcrumb = container.find(class_=re.compile(r'breadcrumb', re.I))
        if breadcrumb:
            links = breadcrumb.find_all('a')
            if len(links) > 1:
                return links[-1].get_text().strip()
        
        # Recherche dans les tags/badges
        tags = container.find_all(class_=re.compile(r'tag|badge|label', re.I))
        for tag in tags:
            text = tag.get_text().strip()
            if text and len(text) < 50:
                return text
        
        return None
    
    def scrape_companies(self, url: str) -> List[Dict]:
        """Scrape toutes les entreprises d'un annuaire"""
        soup = self.fetch_page(url)
        if not soup:
            return []
        
        containers = self.detect_company_containers(soup)
        companies = []
        
        for container in containers:
            company_data = {
                'name': self.extract_company_name(container),
                'category': self.extract_category(container, soup),
                'email': self.extract_email(container),
                'phone': self.extract_phone(container),
                'website': self.extract_website(container),
                'location': self.extract_location(container),
            }
            
            # Ne garder que les entreprises avec au moins un nom
            if company_data['name']:
                companies.append(company_data)
        
        return companies
    
    def find_pagination_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Détecte les liens de pagination sur la page"""
        pagination_urls = []
        
        # Chercher les liens de pagination
        pagination_selectors = [
            {'class': re.compile(r'pagination|pager|page-nav', re.I)},
            {'class': re.compile(r'next|suivant', re.I)},
            {'aria-label': re.compile(r'next|suivant|page', re.I)},
        ]
        
        for selector in pagination_selectors:
            pagination_container = soup.find(attrs=selector)
            if pagination_container:
                links = pagination_container.find_all('a', href=True)
                for link in links:
                    href = link.get('href', '')
                    if href and ('page' in href.lower() or 'p=' in href.lower() or link.get_text().strip().isdigit()):
                        # Convertir en URL absolue si nécessaire
                        if href.startswith('/'):
                            from urllib.parse import urljoin
                            href = urljoin(base_url, href)
                        elif not href.startswith('http'):
                            from urllib.parse import urljoin
                            href = urljoin(base_url, href)
                        pagination_urls.append(href)
        
        return pagination_urls
    
    def scrape_paginated(self, base_url: str, max_pages: int = 10) -> List[Dict]:
        """Scrape plusieurs pages d'un annuaire paginé"""
        all_companies = []
        visited_urls = set()
        
        # D'abord, scraper la page de base
        print(f"Scraping de la page: {base_url}")
        companies = self.scrape_companies(base_url)
        if companies:
            all_companies.extend(companies)
            visited_urls.add(base_url)
        
        # Essayer de détecter les liens de pagination
        soup = self.fetch_page(base_url)
        if soup:
            pagination_links = self.find_pagination_links(soup, base_url)
            for link in pagination_links[:max_pages - 1]:
                if link not in visited_urls:
                    print(f"Scraping de la page: {link}")
                    companies = self.scrape_companies(link)
                    if companies:
                        all_companies.extend(companies)
                        visited_urls.add(link)
        
        # Si pas de pagination détectée, essayer les patterns standards
        if len(visited_urls) == 1:
            for page in range(2, max_pages + 1):
                # Patterns communs de pagination
                pagination_patterns = [
                    f"{base_url}?page={page}",
                    f"{base_url}page/{page}/",
                    f"{base_url}?p={page}",
                    f"{base_url}&page={page}",
                    f"{base_url}/page-{page}",
                ]
                
                found_companies = False
                for pattern in pagination_patterns:
                    if pattern in visited_urls:
                        continue
                    companies = self.scrape_companies(pattern)
                    if companies and len(companies) > 0:
                        all_companies.extend(companies)
                        visited_urls.add(pattern)
                        found_companies = True
                        print(f"Scraping de la page {page}: {pattern}")
                        break
                
                if not found_companies:
                    break
        
        # Dédupliquer par nom (plus intelligent)
        seen_names = set()
        unique_companies = []
        for company in all_companies:
            if not company.get('name'):
                continue
            name_lower = company['name'].lower().strip()
            # Normaliser le nom (enlever espaces multiples, caractères spéciaux)
            name_normalized = re.sub(r'\s+', ' ', name_lower)
            if name_normalized and name_normalized not in seen_names:
                seen_names.add(name_normalized)
                unique_companies.append(company)
        
        print(f"Total d'entreprises uniques trouvées: {len(unique_companies)}")
        return unique_companies

