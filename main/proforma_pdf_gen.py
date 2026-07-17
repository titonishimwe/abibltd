"""Generate proforma PDF bytes (ReportLab — imported only when needed)."""
from html import escape
from io import BytesIO


def render_proforma_pdf_bytes(context):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    company = context['company']
    issue_date = context['issue_date']
    if hasattr(issue_date, 'strftime'):
        issue_date = issue_date.strftime('%d/%m/%Y')

    story = [
        Paragraph(f'<b>{context.get("document_title", "QUOTATION")}</b>', styles['Title']),
        Spacer(1, 8),
        Paragraph(
            f'<b>{context.get("document_number_label", "QUOTE NO.")}</b> '
            f'{context.get("document_number", context["invoice_number"])} &nbsp;|&nbsp; '
            f'<b>Date:</b> {issue_date}<br/>'
            f'{company["phone"]} | TIN {company["tin"]} | {company["email"]}',
            styles['Normal'],
        ),
        Spacer(1, 12),
    ]

    parties = Table(
        [
            ['COMPANY', 'CLIENT'],
            [
                Paragraph(f'<b>{company["legal_name"]}</b><br/>{company["address"]}', styles['Normal']),
                Paragraph(f'<b>{context["client_name"]}</b><br/>TIN: {context["client_tin"]}', styles['Normal']),
            ],
        ],
        colWidths=[9 * cm, 9 * cm],
    )
    parties.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8eef3')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(parties)
    story.append(Spacer(1, 12))

    table_data = [['No', 'Designation', 'Unit', 'Qty', 'Unit price', 'Total']]
    for item in context['line_items']:
        designation = item['designation']
        if item.get('packaging_detail'):
            designation += f"<br/><font size='8'>{item['packaging_detail']}</font>"
        table_data.append([
            str(item['line_no']),
            Paragraph(designation, styles['Normal']),
            item['unit'],
            str(item['quantity']),
            f"{item['unit_price']:,}",
            f"{item['total']:,}",
        ])
    table_data.append(['', '', '', '', 'Total (RWF)', f"{context['total_amount']:,}"])

    items_table = Table(
        table_data,
        colWidths=[1 * cm, 7.5 * cm, 2 * cm, 1.5 * cm, 2.5 * cm, 2.5 * cm],
        repeatRows=1,
    )
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d4e8f7')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -2), 0.5, colors.black),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f5f5f5')),
        ('ALIGN', (3, 1), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 14))

    payments = '<br/>'.join(f'• {escape(p)}' for p in company.get('payments', []))
    if payments:
        story.append(Paragraph(f'<b>Payment accounts:</b><br/>{payments}', styles['Normal']))
        story.append(Spacer(1, 6))
    story.append(Paragraph(
        f'<b>Prepared by:</b> {escape(company["prepared_by"])} — '
        f'{escape(company["prepared_title"])}',
        styles['Normal'],
    ))
    terms = company.get('terms', [])
    if terms:
        story.append(Spacer(1, 12))
        term_lines = '<br/>'.join(
            f'{index}. {escape(term)}' for index, term in enumerate(terms, start=1)
        )
        story.append(Paragraph(f'<b>Terms &amp; Conditions</b><br/>{term_lines}', styles['Normal']))

    doc.build(story)
    return buffer.getvalue()
