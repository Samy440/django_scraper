"""
Générateur de fichiers Excel pour les données scrapées
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from io import BytesIO
from .models import ScrapingSession


def generate_excel_file(session: ScrapingSession) -> bytes:
    """Génère un fichier Excel avec les données des entreprises"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Entreprises"
    
    # En-têtes
    headers = [
        "Nom de l'entreprise",
        "Catégorie/Secteur",
        "Email",
        "Téléphone",
        "Site web",
        "Localisation"
    ]
    
    # Style pour les en-têtes
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # Ajouter les en-têtes
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment
    
    # Ajouter les données
    companies = session.companies.all()
    for row_num, company in enumerate(companies, 2):
        ws.cell(row=row_num, column=1, value=company.name or "")
        ws.cell(row=row_num, column=2, value=company.category or "")
        ws.cell(row=row_num, column=3, value=company.email or "")
        ws.cell(row=row_num, column=4, value=company.phone or "")
        ws.cell(row=row_num, column=5, value=company.website or "")
        ws.cell(row=row_num, column=6, value=company.location or "")
    
    # Ajuster la largeur des colonnes
    column_widths = [35, 25, 30, 20, 40, 40]
    for col_num, width in enumerate(column_widths, 1):
        ws.column_dimensions[get_column_letter(col_num)].width = width
    
    # Ajouter un filtre automatique
    ws.auto_filter.ref = ws.dimensions
    
    # Sauvegarder dans un BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    return output.getvalue()

