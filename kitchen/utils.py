import io
import csv
from decimal import Decimal
from django.http import HttpResponse
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.utils import timezone
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors


def _num_to_words_int(n):
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
            "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
            "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    if n == 0:
        return "Zero"
    if n < 20:
        return ones[n]
    if n < 100:
        return tens[n // 10] + (" " + ones[n % 10] if n % 10 else "")
    if n < 1000:
        return ones[n // 100] + " Hundred" + (" " + _num_to_words_int(n % 100) if n % 100 else "")
    if n < 100000:
        return _num_to_words_int(n // 1000) + " Thousand" + (" " + _num_to_words_int(n % 1000) if n % 1000 else "")
    if n < 10000000:
        return _num_to_words_int(n // 100000) + " Lakh" + (" " + _num_to_words_int(n % 100000) if n % 100000 else "")
    return _num_to_words_int(n // 10000000) + " Crore" + (" " + _num_to_words_int(n % 10000000) if n % 10000000 else "")


def amount_to_words_inr(amount):
    """Convert decimal amount to Indian Rupees & Paise words."""
    amt = Decimal(str(amount)).quantize(Decimal('0.01'))
    rupees = int(amt)
    paise = int((amt - rupees) * 100)
    words = f"{_num_to_words_int(rupees)} Rupees"
    if paise > 0:
        words += f" {_num_to_words_int(paise)} Paise"
    return words + " Only"


def generate_order_invoice_pdf(order):
    """
    Generates an official Indian Tax Invoice PDF modeled on food-delivery tax invoices
    (HSN 996331, CGST 2.5% + SGST 2.5%, itemized discounts, amount in words, FSSAI details).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=30,
        leftMargin=30,
        topMargin=28,
        bottomMargin=28
    )

    styles = getSampleStyleSheet()
    brand_style = ParagraphStyle('Brand', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#e63946'), alignment=1, spaceAfter=2)
    title_style = ParagraphStyle('TaxInvTitle', parent=styles['Heading2'], fontSize=13, textColor=colors.HexColor('#111827'), alignment=1, spaceAfter=8)
    small_style = ParagraphStyle('Small', parent=styles['Normal'], fontSize=8.5, leading=11)
    small_bold = ParagraphStyle('SmallBold', parent=styles['Normal'], fontSize=8.5, leading=11, fontName='Helvetica-Bold')
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=7.8, textColor=colors.HexColor('#4b5563'), alignment=1, leading=10)

    story = []

    # Header
    story.append(Paragraph("<b>Cloud Platter</b>", brand_style))
    story.append(Paragraph("<b>TAX INVOICE</b>", title_style))

    # Two-Column Metadata Block (Customer & Order vs Kitchen & GST/FSSAI)
    left_info = [
        [Paragraph("<b>Invoice To:</b>", small_bold), Paragraph(order.customer_name, small_style)],
        [Paragraph("<b>Customer Address:</b>", small_bold), Paragraph(order.delivery_address, small_style)],
        [Paragraph("<b>Phone:</b>", small_bold), Paragraph(order.customer_phone, small_style)],
        [Paragraph("<b>Order ID:</b>", small_bold), Paragraph(order.order_number, small_style)],
        [Paragraph("<b>Document:</b>", small_bold), Paragraph("INV", small_style)],
        [Paragraph("<b>Invoice No:</b>", small_bold), Paragraph(f"INV-{order.order_number}", small_style)],
        [Paragraph("<b>Date of Invoice:</b>", small_bold), Paragraph(order.created_at.strftime('%d-%m-%Y %H:%M'), small_style)],
        [Paragraph("<b>HSN Code:</b>", small_bold), Paragraph("996331 (Restaurant Service)", small_style)],
    ]
    right_info = [
        [Paragraph("<b>Invoice issued by:</b>", small_bold), Paragraph("Cloud Platter Cloud Kitchen Pvt. Ltd.", small_style)],
        [Paragraph("<b>Kitchen Name:</b>", small_bold), Paragraph("Cloud Platter Central Kitchen", small_style)],
        [Paragraph("<b>Kitchen FSSAI:</b>", small_bold), Paragraph("11220334001799", small_style)],
        [Paragraph("<b>Kitchen Address:</b>", small_bold), Paragraph("Bengaluru, Karnataka 560029, India", small_style)],
        [Paragraph("<b>Place of Supply:</b>", small_bold), Paragraph("Karnataka", small_style)],
        [Paragraph("<b>Category:</b>", small_bold), Paragraph("B2C | Reverse Charge: No", small_style)],
        [Paragraph("<b>Payment Mode:</b>", small_bold), Paragraph(order.get_payment_method_display(), small_style)],
        [Paragraph("<b>Payment Status:</b>", small_bold), Paragraph(order.payment_status, small_style)],
    ]

    left_tbl = Table(left_info, colWidths=[95, 175])
    left_tbl.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('PADDING', (0,0), (-1,-1), 2)]))
    right_tbl = Table(right_info, colWidths=[95, 175])
    right_tbl.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('PADDING', (0,0), (-1,-1), 2)]))

    meta_wrapper = Table([[left_tbl, right_tbl]], colWidths=[276, 276])
    meta_wrapper.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 0.75, colors.HexColor('#374151')),
        ('LINEBEFORE', (1,0), (1,-1), 0.5, colors.HexColor('#9ca3af')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(meta_wrapper)
    story.append(Spacer(1, 10))

    # Itemized Table
    items_data = [["Sr", "Description", "Unit", "Qty", "Unit Price", "Amount(Rs.)", "Discount(Rs.)", "Net Value(Rs.)"]]
    total_qty_discount = order.discount_amount or Decimal('0.00')
    order_subtotal = order.subtotal or Decimal('0.00')

    for idx, item in enumerate(order.items.all(), 1):
        # Proportionally show coupon discount across line items if applicable
        if total_qty_discount > 0 and order_subtotal > 0:
            item_disc = (item.subtotal / order_subtotal * total_qty_discount).quantize(Decimal('0.01'))
        else:
            item_disc = Decimal('0.00')
        net_val = item.subtotal - item_disc
        items_data.append([
            str(idx),
            Paragraph(item.item_name, small_style),
            "OTH",
            str(item.quantity),
            f"{item.price:.2f}",
            f"{item.subtotal:.2f}",
            f"{item_disc:.2f}",
            f"{net_val:.2f}"
        ])

    # Delivery & Packing Charges row
    del_fee = order.delivery_fee or Decimal('0.00')
    items_data.append([
        str(order.items.count() + 1),
        Paragraph("Delivery & Order Packing Charges", small_style),
        "OTH",
        "1",
        f"{del_fee:.2f}",
        f"{del_fee:.2f}",
        "0.00",
        f"{del_fee:.2f}"
    ])

    net_assessable = max(Decimal('0.00'), order_subtotal - total_qty_discount) + del_fee
    items_data.append(["", Paragraph("<b>Subtotal (Net Assessable Value)</b>", small_bold), "", "", "", f"{order_subtotal + del_fee:.2f}", f"{total_qty_discount:.2f}", f"{net_assessable:.2f}"])

    items_table = Table(items_data, colWidths=[24, 178, 34, 30, 62, 72, 72, 80])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1d3557')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (2, 0), (3, -1), 'CENTER'),
        ('ALIGN', (4, 0), (-1, -1), 'RIGHT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#9ca3af')),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f3f4f6')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 8))

    # Taxes Breakdown (CGST 2.5% + SGST 2.5%)
    total_tax = order.tax_amount or Decimal('0.00')
    cgst = (total_tax / Decimal('2')).quantize(Decimal('0.01'))
    sgst = total_tax - cgst

    tax_data = [
        ["", "Taxes", "Rate", "Amount (Rs.)"],
        ["", "IGST", "0%", "0.00"],
        ["", "CGST", "2.5%", f"{cgst:.2f}"],
        ["", "SGST / UTGST", "2.5%", f"{sgst:.2f}"],
        ["", "Total Taxes", "5.0%", f"{total_tax:.2f}"],
        ["", "Invoice Total", "", f"Rs. {order.total_amount:.2f}"],
    ]
    tax_table = Table(tax_data, colWidths=[280, 112, 60, 100])
    tax_table.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('FONTNAME', (1, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (1, -2), (-1, -1), 'Helvetica-Bold'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('LINEABOVE', (1, -2), (-1, -2), 0.5, colors.HexColor('#374151')),
        ('BACKGROUND', (1, -1), (-1, -1), colors.HexColor('#fef2f2')),
        ('TEXTCOLOR', (1, -1), (-1, -1), colors.HexColor('#b91c1c')),
        ('PADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(tax_table)
    story.append(Spacer(1, 8))

    # Amount in words & Signature
    words_tbl = Table([
        [Paragraph("<b>Invoice total in words:</b>", small_bold), Paragraph(amount_to_words_inr(order.total_amount), small_bold)],
        [Paragraph("<b>Authorized Signature:</b>", small_bold), Paragraph(f"Digitally Signed by Cloud Platter Cloud Kitchen ({order.created_at.strftime('%d-%m-%Y')})", small_style)],
    ], colWidths=[140, 412])
    words_tbl.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#374151')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#9ca3af')),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(words_tbl)
    story.append(Spacer(1, 10))

    # Footer
    story.append(Paragraph("Cloud Platter Cloud Kitchen Pvt. Ltd. | FSSAI Lic. No: 11220334001799 | HSN: 996331", footer_style))
    story.append(Paragraph("Thank you for ordering with Cloud Platter! Freshly prepared, hygienically packed.", footer_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


def send_order_confirmation_email(order):
    """
    Sends an order confirmation email to the customer with full order details
    and attaches the generated Tax Invoice PDF.
    Returns (True, mode_or_info) on success, or (False, error_message) on failure.
    """
    recipient = order.customer.email
    if not recipient:
        return False, "Customer has no email address."

    pdf_bytes = generate_order_invoice_pdf(order)
    subject = f"Order Placed! #{order.order_number} - Cloud Platter"

    items_lines = []
    items_html_rows = []
    for idx, item in enumerate(order.items.all(), 1):
        items_lines.append(f"  {idx}. {item.item_name} x {item.quantity} = Rs. {item.subtotal:.2f}")
        items_html_rows.append(
            f"<tr><td style='padding:6px;border-bottom:1px solid #eee;'>{idx}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #eee;'>{item.item_name}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #eee;text-align:center;'>{item.quantity}</td>"
            f"<td style='padding:6px;border-bottom:1px solid #eee;text-align:right;'>₹{item.subtotal:.2f}</td></tr>"
        )

    discount_line = f"Coupon Discount ({order.coupon_code}): -Rs. {order.discount_amount:.2f}\n" if order.discount_amount > 0 else ""
    discount_html = f"<tr><td colspan='3' style='padding:5px;color:#16a34a;'>Discount ({order.coupon_code}):</td><td style='padding:5px;text-align:right;color:#16a34a;'>-₹{order.discount_amount:.2f}</td></tr>" if order.discount_amount > 0 else ""

    text_body = (
        f"Hello {order.customer_name},\n\n"
        f"Your order #{order.order_number} has been placed successfully with Cloud Platter!\n\n"
        f"Order Summary:\n"
        + "\n".join(items_lines) + "\n\n"
        f"Items Subtotal: Rs. {order.subtotal:.2f}\n"
        f"{discount_line}"
        f"Tax & GST (5% - CGST 2.5% + SGST 2.5%): Rs. {order.tax_amount:.2f}\n"
        f"Delivery & Packing Charges: Rs. {order.delivery_fee:.2f}\n"
        f"Total Amount: Rs. {order.total_amount:.2f}\n\n"
        f"Delivery Address: {order.delivery_address}\n"
        f"Phone: {order.customer_phone}\n"
        f"Payment Method: {order.get_payment_method_display()} ({order.payment_status})\n"
        f"Special Instructions: {order.special_instructions or 'None'}\n\n"
        f"Please find your official Tax Invoice PDF attached to this email.\n\n"
        f"Thank you for choosing Cloud Platter!"
    )

    html_body = f"""
    <div style="font-family:Segoe UI,Arial,sans-serif;max-width:620px;margin:auto;border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;">
        <div style="background:#111a28;color:#fff;padding:18px 24px;">
            <h2 style="margin:0;color:#e63946;">Cloud Platter</h2>
            <p style="margin:4px 0 0;font-size:13px;color:#cbd5e1;">Order Confirmation &amp; Tax Invoice</p>
        </div>
        <div style="padding:22px 24px;color:#1f2937;">
            <p>Hi <strong>{order.customer_name}</strong>,</p>
            <p>Your order <strong>#{order.order_number}</strong> has been placed and is being prepared in our kitchen!</p>
            <table style="width:100%;border-collapse:collapse;margin:16px 0;font-size:14px;">
                <thead>
                    <tr style="background:#f3f4f6;text-align:left;">
                        <th style="padding:8px;">#</th>
                        <th style="padding:8px;">Item</th>
                        <th style="padding:8px;text-align:center;">Qty</th>
                        <th style="padding:8px;text-align:right;">Amount</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(items_html_rows)}
                </tbody>
                <tfoot>
                    <tr><td colspan="3" style="padding:5px;color:#6b7280;">Items Subtotal:</td><td style="padding:5px;text-align:right;">₹{order.subtotal:.2f}</td></tr>
                    {discount_html}
                    <tr><td colspan="3" style="padding:5px;color:#6b7280;">Tax &amp; GST (5%):</td><td style="padding:5px;text-align:right;">₹{order.tax_amount:.2f}</td></tr>
                    <tr><td colspan="3" style="padding:5px;color:#6b7280;">Delivery &amp; Packing Charges:</td><td style="padding:5px;text-align:right;">₹{order.delivery_fee:.2f}</td></tr>
                    <tr style="background:#fef2f2;font-weight:bold;color:#b91c1c;">
                        <td colspan="3" style="padding:8px;">Total Payable:</td>
                        <td style="padding:8px;text-align:right;">₹{order.total_amount:.2f}</td>
                    </tr>
                </tfoot>
            </table>
            <div style="background:#f9fafb;padding:12px 14px;border-radius:8px;font-size:13px;">
                <p style="margin:4px 0;"><strong>Delivery Address:</strong> {order.delivery_address}</p>
                <p style="margin:4px 0;"><strong>Phone:</strong> {order.customer_phone}</p>
                <p style="margin:4px 0;"><strong>Payment Method:</strong> {order.get_payment_method_display()} ({order.payment_status})</p>
                <p style="margin:4px 0;"><strong>Special Instructions:</strong> {order.special_instructions or 'None'}</p>
            </div>
            <p style="margin-top:16px;font-size:13px;color:#4b5563;">Your official <strong>Tax Invoice PDF</strong> is attached to this email.</p>
        </div>
    </div>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient],
    )
    email.attach_alternative(html_body, "text/html")
    email.attach(f"Tax_Invoice_{order.order_number}.pdf", pdf_bytes, "application/pdf")
    try:
        email.send(fail_silently=False)
        is_smtp = 'smtp' in settings.EMAIL_BACKEND.lower()
        return True, ('smtp' if is_smtp else 'file')
    except Exception as exc:
        return False, str(exc)


def generate_sales_csv_response(orders):
    """
    Generates downloadable CSV for sales/orders.
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="cloudplatter_sales_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['Order #', 'Date', 'Customer', 'Phone', 'Payment Method', 'Status', 'Subtotal (INR)', 'Coupon', 'Discount (INR)', 'Tax (INR)', 'Delivery (INR)', 'Total Amount (INR)'])

    for order in orders:
        writer.writerow([
            order.order_number,
            order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            order.customer_name,
            order.customer_phone,
            order.payment_method,
            order.status,
            f"{order.subtotal:.2f}",
            order.coupon_code or '-',
            f"{order.discount_amount:.2f}",
            f"{order.tax_amount:.2f}",
            f"{order.delivery_fee:.2f}",
            f"{order.total_amount:.2f}"
        ])

    return response


def sync_order_live_status(order):
    """
    Automatically advances order status based on elapsed time since creation:
      0 - 1 min   -> PENDING (Order Placed)
      1 - 2 mins  -> PREPARING (In Kitchen / Preparing)
      2 - 4 mins  -> READY (Ready for Dispatch)
      4+ mins     -> DELIVERED (Delivered)
    Respects CANCELLED orders and never regresses an order pushed forward manually.
    """
    if order.status in ('DELIVERED', 'CANCELLED'):
        return order

    elapsed = (timezone.now() - order.created_at).total_seconds()
    if elapsed < 60:
        target = 'PENDING'
    elif elapsed < 120:
        target = 'PREPARING'
    elif elapsed < 240:
        target = 'READY'
    else:
        target = 'DELIVERED'

    rank = {'PENDING': 0, 'PREPARING': 1, 'READY': 2, 'DELIVERED': 3}
    if rank.get(target, 0) > rank.get(order.status, 0):
        order.status = target
        if target == 'DELIVERED':
            order.payment_status = 'PAID'
        order.save(update_fields=['status', 'payment_status', 'updated_at'])

    return order
