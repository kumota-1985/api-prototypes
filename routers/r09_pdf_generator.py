import tempfile
from typing import List
from fastapi import APIRouter, HTTPException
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

@router.post("/invoice")
async def generate_invoice_pdf(request: CreateInvoiceRequest):
    """
    パラメータ（会社名、宛先、請求項目など）を基に、
    ReportLabを使用して美しいPDF形式の請求書（Invoice）を動的に生成し、返却します。
    """
    # 一時ファイルの作成
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf_path = temp_file.name

    try:
        # ドキュメントの設定
        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=letter,
            rightMargin=30,
            leftMargin=30,
            topMargin=30,
            bottomMargin=30
        )

        styles = getSampleStyleSheet()
        
        # カスタムスタイルの定義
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

        # 1. ヘッダー（タイトルと請求書情報）
        story.append(Paragraph("INVOICE", title_style))
        story.append(Spacer(1, 10))

        # 2. メタ情報テーブル（送信元、宛先、日付など）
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
            ("SPAN", (0, 1), (1, 1)), # Toの部分をスパン
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 20))

        # 3. 請求明細テーブル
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

        # 合計金額行
        tax = subtotal * 0.10  # 簡易的な消費税10%
        grand_total = subtotal + tax

        table_data.append(["", "", Paragraph("<b>Subtotal</b>", normal_style), Paragraph(f"${subtotal:,.2f}", normal_style)])
        table_data.append(["", "", Paragraph("<b>Tax (10%)</b>", normal_style), Paragraph(f"${tax:,.2f}", normal_style)])
        table_data.append(["", "", Paragraph("<b>Grand Total</b>", bold_style), Paragraph(f"${grand_total:,.2f}", bold_style)])

        # 明細テーブルのスタイル設定
        items_table = Table(table_data, colWidths=[300, 50, 90, 100])
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF2F7")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),  # 数量・価格・合計は右寄せ
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -4), 0.5, colors.HexColor("#CBD5E0")),  # 明細部分のみグリッド
            ("LINEABOVE", (2, -3), (3, -1), 1, colors.HexColor("#1A365D")), # 合計欄の上に線
        ]))
        
        story.append(items_table)
        story.append(Spacer(1, 30))

        # 4. フッターメモ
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
