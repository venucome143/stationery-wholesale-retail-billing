import html
import os
import webbrowser
from pathlib import Path

SHOP_NAME = "STATIONERY WHOLESALE & RETAIL COUNTER"
SHOP_SUBTITLE = "Paper, Writing & Desk Supplies"
SHOP_ADDRESS = "Main Market Road, Bengaluru, Karnataka"
SHOP_PHONE = "Phone: +91 98450 00000"


def generate_and_open_invoice(
    inv_id,
    inv_date,
    customer_info,
    cart_items,
    subtotal,
    discount,
    total_amount,
    paper_size="A4",
):
    """
    Generates a print-ready HTML invoice (A4 or Small 80mm Thermal Receipt)
    and opens it in the laptop's browser with the Print / Save as PDF dialog ready.
    """
    invoices_dir = Path("invoices")
    invoices_dir.mkdir(exist_ok=True)

    _cust_id, cust_name, cust_phone, cust_gst = customer_info
    safe_name = html.escape(cust_name or "Walk-In Customer")
    safe_phone = html.escape(cust_phone or "-")
    safe_gst = html.escape(cust_gst or "N/A")

    if paper_size == "80mm":
        html_content = _build_thermal_80mm_html(
            inv_id, inv_date, safe_name, safe_phone, safe_gst,
            cart_items, subtotal, discount, total_amount,
        )
        file_path = invoices_dir / f"Invoice_{inv_id}_Small_80mm.html"
    else:
        html_content = _build_a4_html(
            inv_id, inv_date, safe_name, safe_phone, safe_gst,
            cart_items, subtotal, discount, total_amount,
        )
        file_path = invoices_dir / f"Invoice_{inv_id}_A4.html"

    file_path.write_text(html_content, encoding="utf-8")
    webbrowser.open(file_path.resolve().as_uri())
    return str(file_path.resolve())


def _build_a4_html(
    inv_id, inv_date, cust_name, cust_phone, cust_gst,
    cart_items, subtotal, discount, total_amount,
):
    rows_html = []
    for idx, item in enumerate(cart_items, start=1):
        rows_html.append(f"""
            <tr>
                <td class="center">{idx}</td>
                <td>{html.escape(str(item['code']))}</td>
                <td>{html.escape(str(item['name']))}</td>
                <td class="center">{html.escape(str(item['mode']))}</td>
                <td class="right">{item['unit_price']:.2f}</td>
                <td class="center">{item['qty']}</td>
                <td class="right">{item['line_total']:.2f}</td>
            </tr>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Invoice #{inv_id} - A4</title>
<style>
    @page {{ size: A4 portrait; margin: 14mm; }}
    body {{
        font-family: 'Segoe UI', Arial, sans-serif;
        color: #111827;
        background: #f3f4f6;
        margin: 0;
        padding: 20px;
    }}
    .toolbar {{
        max-width: 800px;
        margin: 0 auto 14px auto;
        display: flex;
        justify-content: flex-end;
        gap: 10px;
    }}
    .btn {{
        background: #1d4ed8;
        color: #ffffff;
        border: none;
        padding: 10px 18px;
        border-radius: 6px;
        font-size: 14px;
        font-weight: 600;
        cursor: pointer;
    }}
    .btn:hover {{ background: #1e40af; }}
    .invoice-box {{
        max-width: 800px;
        margin: 0 auto;
        background: #ffffff;
        padding: 32px;
        border: 1px solid #d1d5db;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    }}
    .header {{
        display: flex;
        justify-content: space-between;
        border-bottom: 2px solid #1e293b;
        padding-bottom: 14px;
        margin-bottom: 18px;
    }}
    .shop-title {{ font-size: 20px; font-weight: 700; color: #0f172a; margin: 0; }}
    .muted {{ color: #4b5563; font-size: 13px; margin: 3px 0; }}
    .inv-meta {{ text-align: right; font-size: 13px; }}
    .inv-meta h2 {{ margin: 0 0 6px 0; color: #1d4ed8; font-size: 22px; }}
    .customer-box {{
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 12px 16px;
        border-radius: 6px;
        margin-bottom: 20px;
        font-size: 13.5px;
    }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; font-size: 13.5px; }}
    th {{
        background: #1e293b;
        color: #ffffff;
        padding: 10px 8px;
        text-align: left;
    }}
    td {{ border-bottom: 1px solid #e5e7eb; padding: 9px 8px; }}
    .center {{ text-align: center; }}
    .right {{ text-align: right; }}
    .summary {{
        width: 300px;
        margin-left: auto;
        font-size: 14px;
    }}
    .summary-row {{
        display: flex;
        justify-content: space-between;
        padding: 6px 0;
        border-bottom: 1px solid #e5e7eb;
    }}
    .grand-total {{
        font-size: 17px;
        font-weight: 700;
        color: #047857;
        border-top: 2px solid #0f172a;
        border-bottom: 2px solid #0f172a;
        padding: 10px 0;
        margin-top: 6px;
    }}
    .footer {{
        margin-top: 40px;
        display: flex;
        justify-content: space-between;
        font-size: 12.5px;
        color: #4b5563;
    }}
    .sig-line {{
        border-top: 1px solid #6b7280;
        width: 180px;
        text-align: center;
        padding-top: 6px;
    }}
    @media print {{
        body {{ background: #ffffff; padding: 0; }}
        .toolbar {{ display: none; }}
        .invoice-box {{ border: none; box-shadow: none; padding: 0; max-width: 100%; }}
    }}
</style>
</head>
<body>
    <div class="toolbar">
        <button class="btn" onclick="window.print()">Print / Save as PDF (A4)</button>
    </div>

    <div class="invoice-box">
        <div class="header">
            <div>
                <p class="shop-title">{SHOP_NAME}</p>
                <p class="muted">{SHOP_SUBTITLE}</p>
                <p class="muted">{SHOP_ADDRESS}</p>
                <p class="muted">{SHOP_PHONE}</p>
            </div>
            <div class="inv-meta">
                <h2>INVOICE</h2>
                <div><strong>Invoice No:</strong> #{inv_id}</div>
                <div><strong>Date:</strong> {inv_date}</div>
            </div>
        </div>

        <div class="customer-box">
            <strong>Bill To:</strong> {cust_name}<br>
            <strong>Phone:</strong> {cust_phone} &nbsp; | &nbsp; <strong>GSTIN:</strong> {cust_gst}
        </div>

        <table>
            <thead>
                <tr>
                    <th class="center" style="width:40px;">#</th>
                    <th style="width:90px;">Code</th>
                    <th>Item Description</th>
                    <th class="center" style="width:90px;">Mode</th>
                    <th class="right" style="width:105px;">Rate (Rs.)</th>
                    <th class="center" style="width:65px;">Qty</th>
                    <th class="right" style="width:115px;">Amount (Rs.)</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows_html)}
            </tbody>
        </table>

        <div class="summary">
            <div class="summary-row">
                <span>Subtotal:</span>
                <span>Rs. {subtotal:.2f}</span>
            </div>
            <div class="summary-row">
                <span>Discount:</span>
                <span>- Rs. {discount:.2f}</span>
            </div>
            <div class="summary-row grand-total">
                <span>Grand Total:</span>
                <span>Rs. {total_amount:.2f}</span>
            </div>
        </div>

        <div class="footer">
            <div>Thank you for your business!<br>Goods once sold will not be taken back.</div>
            <div class="sig-line">Authorized Signature</div>
        </div>
    </div>

    <script>
        window.onload = function() {{
            setTimeout(function() {{ window.print(); }}, 350);
        }};
    </script>
</body>
</html>
"""


def _build_thermal_80mm_html(
    inv_id, inv_date, cust_name, cust_phone, cust_gst,
    cart_items, subtotal, discount, total_amount,
):
    rows_html = []
    for item in cart_items:
        rows_html.append(f"""
            <tr>
                <td colspan="3" class="item-name">{html.escape(str(item['name']))} ({html.escape(str(item['mode'][0]))})</td>
            </tr>
            <tr>
                <td>{item['qty']} x {item['unit_price']:.2f}</td>
                <td></td>
                <td class="right">{item['line_total']:.2f}</td>
            </tr>
        """)

    gst_line = f"<div>GST: {cust_gst}</div>" if cust_gst != "N/A" else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Receipt #{inv_id} - 80mm</title>
<style>
    @page {{ size: 80mm auto; margin: 3mm; }}
    body {{
        font-family: 'Consolas', 'Courier New', monospace;
        background: #f3f4f6;
        margin: 0;
        padding: 16px;
        color: #000000;
    }}
    .toolbar {{
        text-align: center;
        margin-bottom: 12px;
    }}
    .btn {{
        background: #047857;
        color: #ffffff;
        border: none;
        padding: 8px 16px;
        border-radius: 5px;
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
    }}
    .receipt {{
        width: 74mm;
        margin: 0 auto;
        background: #ffffff;
        padding: 10px;
        border: 1px dashed #9ca3af;
        font-size: 12px;
        line-height: 1.4;
    }}
    .center {{ text-align: center; }}
    .right {{ text-align: right; }}
    .divider {{ border-top: 1px dashed #000000; margin: 7px 0; }}
    .shop {{ font-size: 13px; font-weight: bold; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 11.5px; }}
    .item-name {{ font-weight: bold; padding-top: 4px; }}
    .total-line {{ font-size: 14px; font-weight: bold; }}
    @media print {{
        body {{ background: #ffffff; padding: 0; }}
        .toolbar {{ display: none; }}
        .receipt {{ border: none; width: 100%; padding: 0; margin: 0; }}
    }}
</style>
</head>
<body>
    <div class="toolbar">
        <button class="btn" onclick="window.print()">Print / Save PDF (Small 80mm)</button>
    </div>

    <div class="receipt">
        <div class="center">
            <div class="shop">{SHOP_NAME}</div>
            <div>{SHOP_ADDRESS}</div>
            <div>{SHOP_PHONE}</div>
        </div>

        <div class="divider"></div>
        <div>Inv No : #{inv_id}</div>
        <div>Date   : {inv_date}</div>
        <div>Cust   : {cust_name}</div>
        <div>Phone  : {cust_phone}</div>
        {gst_line}
        <div class="divider"></div>

        <table>
            <thead>
                <tr>
                    <th align="left">Item / Qty x Rate</th>
                    <th></th>
                    <th align="right">Amt</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows_html)}
            </tbody>
        </table>

        <div class="divider"></div>
        <table>
            <tr><td>Subtotal</td><td class="right">Rs. {subtotal:.2f}</td></tr>
            <tr><td>Discount</td><td class="right">- Rs. {discount:.2f}</td></tr>
            <tr class="total-line"><td>TOTAL</td><td class="right">Rs. {total_amount:.2f}</td></tr>
        </table>

        <div class="divider"></div>
        <div class="center">Thank you! Visit Again.</div>
    </div>

    <script>
        window.onload = function() {{
            setTimeout(function() {{ window.print(); }}, 350);
        }};
    </script>
</body>
</html>
"""