# formatting templates for report types
#  HTML_REPORT_TEMPLATE

# replace with real

# A clean, mobile-responsive HTML layout optimized for executives
HTML_REPORT_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; color: #333; }}
        .header {{ font-size: 20px; font-weight: bold; border-bottom: 2px solid #333; padding-bottom: 10px; margin-bottom: 20px; }}
        .card-container {{ display: flex; gap: 15px; margin-bottom: 20px; }}
        .card {{ flex: 1; border: 1px solid #ddd; padding: 15px; border-radius: 5px; background: #fafafa; }}
        .card-title {{ font-size: 12px; color: #666; text-transform: uppercase; }}
        .card-value {{ font-size: 24px; font-weight: bold; margin: 5px 0; }}
        .trend-up {{ color: #00875a; font-size: 14px; }} /* Use #de350b for Red Up if targeting mainland China */
    </style>
</head>
<body>
    <div class="header">Executive Performance Summary | {date}</div>
    <div class="card-container">
        <div class="card">
            <div class="card-title">Total Revenue</div>
            <div class="card-value">${revenue:,.2f}</div>
            <div class="trend-up">▲ +{revenue_growth}% vs LW</div>
        </div>
        <div class="card">
            <div class="card-title">Active Users</div>
            <div class="card-value">{active_users:,}</div>
        </div>
    </div>
</body>
</html>
"""

EMAIL_CONFIG = {
    "sender": "reports@yourcompany.com",
    "smtp_server": "://yourprovider.com",
    "smtp_port": 587,
    "smtp_username": "your_username_here",
    "smtp_password": "your_password_here"
}
