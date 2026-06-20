import os
import tempfile
from typing import List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel

# ReportLabのインポート
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

router = APIRouter(
    prefix="/pdf-generator",
    tags=["09. HTMLからのPDF生成"],
)

class InvoiceItem(BaseModel):
    description: str
    quantity: int
    unit_price: float

class CreateInvoiceRequest(BaseModel):
    company_name: str
    client_name: str
    invoice_number: str
    date: str
    items: List[InvoiceItem]

def cleanup_file(filepath: str):
    """不要になった一時ファイルを削除するヘルパー"""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception as e:
        print(f"一時ファイルの削除に失敗しました {filepath}: {str(e)}")

@router.post("/invoice")
def generate_invoice_pdf(
    request: CreateInvoiceRequest,
    background_tasks: BackgroundTasks
):
    """
    請求書情報を元に、美しいPDF形式の請求書（Invoice）を動的に生成し返却します。
    (同期スレッドプールおよびBackgroundTasksによる一時ファイル削除を適用済み)
    """
    # 一時ファイルの作成
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf_path = temp_file.name
    temp_file.close() # ReportLabで書き込めるようにディスク上のフックを閉じる

    # レスポンス完了後に一時ファイルを確実に削除する
    background_tasks.add_task(cleanup_file, pdf_path)

    try:
        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=letter,
            rightMargin=30,
            leftMargin=30,
            topMargin=30,
            bottomMargin=30
        )

        styles = getSampleStyleSheet()
        
        # カスタムスタイル
        title_style = ParagraphStyle(
            name="TitleStyle",
            parent=styles["Heading1"],
            fontSize=24,
            leading=28,
            textColor=colors.HexColor("#1A365D"),
            spaceAfter=15
        )
        
        normal_style = ParagraphStyle(
            name="NormalStyle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#2D3748")
        )

        bold_style = ParagraphStyle(
            name="BoldStyle",
            parent=normal_style,
            fontName="Helvetica-Bold"
        )

        story = []

        # 1. ヘッダー
        story.append(Paragraph("INVOICE", title_style))
        story.append(Spacer(1, 10))

        # 2. メタ情報テーブル
        meta_data = [
            [
                Paragraph(f"<b>From:</b><br/>{request.company_name}", normal_style),
                Paragraph(f"<b>Invoice No:</b> {request.invoice_number}<br/><b>Date:</b> {request.date}", normal_style)
            ],
            [
                Paragraph(f"<b>To:</b><br/>{request.client_name}", normal_style),
                ""
            ]
        ]
        
        meta_table = Table(meta_data, colWidths=[270, 270])
        meta_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("SPAN", (0, 1), (1, 1)),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 20))

        # 3. 請求明細
        table_data = [
            [
                Paragraph("<b>Description</b>", bold_style),
                Paragraph("<b>Qty</b>", bold_style),
                Paragraph("<b>Unit Price</b>", bold_style),
                Paragraph("<b>Total</b>", bold_style)
            ]
        ]

        subtotal = 0.0
        for item in request.items:
            total_item = item.quantity * item.unit_price
            subtotal += total_item
            table_data.append([
                Paragraph(item.description, normal_style),
                Paragraph(str(item.quantity), normal_style),
                Paragraph(f"${item.unit_price:,.2f}", normal_style),
                Paragraph(f"${total_item:,.2f}", normal_style)
            ])

        tax = subtotal * 0.10
        grand_total = subtotal + tax

        table_data.append(["", "", Paragraph("<b>Subtotal</b>", normal_style), Paragraph(f"${subtotal:,.2f}", normal_style)])
        table_data.append(["", "", Paragraph("<b>Tax (10%)</b>", normal_style), Paragraph(f"${tax:,.2f}", normal_style)])
        table_data.append(["", "", Paragraph("<b>Grand Total</b>", bold_style), Paragraph(f"${grand_total:,.2f}", bold_style)])

        items_table = Table(table_data, colWidths=[300, 50, 90, 100])
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF2F7")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -4), 0.5, colors.HexColor("#CBD5E0")),
            ("LINEABOVE", (2, -3), (3, -1), 1, colors.HexColor("#1A365D")),
        ]))
        
        story.append(items_table)
        story.append(Spacer(1, 30))
        story.append(Paragraph("Thank you for your business!", bold_style))

        # PDFビルド
        doc.build(story)

        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"invoice_{request.invoice_number}.pdf"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF生成中にエラーが発生しました: {str(e)}")
