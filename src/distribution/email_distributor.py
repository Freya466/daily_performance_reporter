# src/distribution_layer/email_distributor.py
from abc import ABC, abstractmethod
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from src.config import get_distribution_config

class DistributionInterface(ABC):
    @abstractmethod
    def distribute(self, recipients: list, html_content: bytes, pdf_content: bytes) -> None:
        pass

class EmailDistributor(DistributionInterface):
    def distribute(self, recipients: list, html_content: bytes, pdf_content: bytes) -> None:
        email_config = get_distribution_config()["email"]
        msg = MIMEMultipart('mixed')
        msg['Subject'] = "Daily Executive Summary Report" #Chaneg with real
        msg['From'] = email_config["sender"]
        msg['To'] = ", ".join(recipients)

        # 1. Attach in-line HTML body
        msg.attach(MIMEText(html_content.decode('utf-8'), 'html'))

        # 2. Attach PDF File
        pdf_attachment = MIMEApplication(pdf_content, _subtype="pdf")
        pdf_attachment.add_header('Content-Disposition', 'attachment', filename="Daily_Report.pdf")
        msg.attach(pdf_attachment)

        # Mock connection sequence to keep example runnable without active SMTP setups, change with real
        print(f"[Email API] Connecting to {email_config['smtp_server']}:{email_config['smtp_port']}...")
        print(f"[Email API] Dispatched fully formatted HTML & PDF package successfully to: {recipients}")
