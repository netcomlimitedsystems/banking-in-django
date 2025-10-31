from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from django.http import HttpResponse
from .models import Transaction

def generate_pdf_statement(account, start_date, end_date):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="statement_{account.account_number}.pdf"'
    
    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter
    
    # Title
    p.setFont("Helvetica-Bold", 16)
    p.drawString(1 * inch, height - 1 * inch, f"Account Statement for {account.account_number}")
    
    # Period
    p.setFont("Helvetica", 12)
    p.drawString(1 * inch, height - 1.5 * inch, f"Period: {start_date} to {end_date}")
    
    # Transactions
    transactions = Transaction.objects.filter(
        (models.Q(from_account=account) | models.Q(to_account=account)),
        created_at__date__range=[start_date, end_date]
    ).order_by('created_at')
    
    y = height - 2 * inch
    for transaction in transactions:
        if y < 1 * inch:
            p.showPage()
            y = height - 1 * inch
            p.setFont("Helvetica", 10)
        
        line = f"{transaction.created_at.date()} - {transaction.get_transaction_type_display()} - ${transaction.amount}"
        p.drawString(1 * inch, y, line)
        y -= 0.2 * inch
    
    p.showPage()
    p.save()
    return response