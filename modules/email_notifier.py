"""
Module 7: Email Alert
Sends low-stock restock alerts using smtplib.
The SMTP details come from the Settings page (settings.json).
"""
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


class EmailNotifier:
    def __init__(self, settings):
        self.smtp_server = settings.get("smtp_server", "")
        self.smtp_port = int(settings.get("smtp_port", 587))
        self.sender_email = settings.get("sender_email", "")
        self.sender_password = settings.get("sender_password", "")
        self.receiver_email = settings.get("receiver_email", "")

    def is_configured(self):
        return all([self.smtp_server, self.sender_email,
                    self.sender_password, self.receiver_email])

    def send_email(self, subject, html_body):
        """Send one HTML email. Returns (True/False, message)."""
        if not self.is_configured():
            return False, "Email settings are incomplete. Please fill them on the Settings page."

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = self.sender_email
        msg["To"] = self.receiver_email
        msg.attach(MIMEText(html_body, "html"))

        # Several receivers can be entered with commas
        receivers = [e.strip() for e in self.receiver_email.split(",") if e.strip()]

        try:
            if self.smtp_port == 465:
                # Port 465 uses SSL from the start
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, timeout=20)
            else:
                # Port 587 starts plain, then switches to TLS
                server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=20)
                server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.sendmail(self.sender_email, receivers, msg.as_string())
            server.quit()
            return True, f"Email sent to {', '.join(receivers)}"
        except smtplib.SMTPAuthenticationError:
            return False, "Login failed. Check the sender email and App Password."
        except Exception as e:
            return False, f"Could not send email: {e}"

    def send_test_email(self):
        body = """
        <h3>Test email from Retail Sales & Inventory Dashboard</h3>
        <p>Your email settings are working correctly.</p>
        """
        return self.send_email("Test Email - Retail Dashboard", body)

    def send_low_stock_alert(self, low_stock_items):
        """Build a table of low-stock items and email it."""
        if not low_stock_items:
            return False, "No low-stock items. No alert needed."

        rows = ""
        for item in low_stock_items:
            color = "#c0392b" if item["current_stock"] <= 0 else "#d35400"
            rows += f"""
            <tr>
                <td>{item['sku']}</td>
                <td>{item['product_name']}</td>
                <td>{item['category']}</td>
                <td style="color:{color}; font-weight:bold;">{int(item['current_stock'])}</td>
                <td>{int(item['reorder_threshold'])}</td>
            </tr>"""

        today = datetime.now().strftime("%d %b %Y, %I:%M %p")
        body = f"""
        <h2 style="color:#c0392b;">Low Stock Restock Alert</h2>
        <p>{len(low_stock_items)} product(s) are at or below their reorder level ({today}).</p>
        <table border="1" cellpadding="8" cellspacing="0" style="border-collapse:collapse;">
            <tr style="background:#2c3e50; color:white;">
                <th>SKU</th><th>Product</th><th>Category</th>
                <th>Current Stock</th><th>Reorder Level</th>
            </tr>
            {rows}
        </table>
        <p>Please place restock orders for these items.</p>
        <p><i>- Retail Sales & Inventory Dashboard</i></p>
        """
        subject = f"Restock Alert: {len(low_stock_items)} item(s) low on stock"
        return self.send_email(subject, body)
