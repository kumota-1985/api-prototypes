from app.routers.r09_pdf_generator import generate_invoice_pdf, CreateInvoiceRequest, InvoiceItem
from fastapi import BackgroundTasks

req = CreateInvoiceRequest(
    company_name="Test Company",
    client_name="John Doe",
    invoice_number="INV-2026-001",
    date="2026-06-21",
    items=[InvoiceItem(description="Test item", quantity=1, unit_price=10.0)]
)

bg = BackgroundTasks()
try:
    generate_invoice_pdf(req, bg)
    print("Success!")
except Exception as e:
    import traceback
    traceback.print_exc()
