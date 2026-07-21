# formatting templates for report types
#  HTML_REPORT_TEMPLATE

from jinja2 import Template

# Machine column key -> display label, per docs/report_spec.md "Table Layout".
COLUMN_LABELS = {
    "product_name": "Product Name",
    "product_strategy": "Product Strategy",
    "strategy_structure": "Strategy Structure",
    "nav_date": "NAV Date",
    "one_day_return": "1-Day Return",
    "five_day_return": "5-Day Return",
    "twenty_day_return": "20-Day Return",
    "ytd_return": "YTD Return",
    "max_drawdown": "Max Drawdown",
    "annual_return": "Annual Return",
}

# Renders the Daily Performance Report per docs/report_spec.md:
# one table per section (consistent column layout), row numbering
# restarts each section, empty sections still show their heading,
# missing values fall back to the configured placeholder.
HTML_REPORT_TEMPLATE = Template("""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { font-family: Arial, "Microsoft YaHei", "SimSun", "Noto Sans CJK SC", sans-serif; margin: 0; padding: 20px; color: #333; }
        .header { font-size: 20px; font-weight: bold; border-bottom: 2px solid #333; padding-bottom: 10px; margin-bottom: 5px; }
        .metadata { font-size: 12px; color: #666; margin-bottom: 20px; }
        .section { margin-bottom: 30px; }
        .section-title { font-size: 16px; font-weight: bold; margin-bottom: 8px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { border: 1px solid #ddd; padding: 6px 10px; font-size: 13px; text-align: left; }
        th { background: #fafafa; text-transform: uppercase; font-size: 11px; color: #666; }
        .no-data { padding: 10px; color: #666; font-style: italic; }
    </style>
</head>
<body>
    <div class="header">{{ report_title }}</div>
    <div class="metadata">
        Report Date: {{ report_date }} | Generated: {{ generation_date }} | Spec Version: {{ spec_version }}
    </div>

    {% for section_name, rows in sections %}
    <div class="section">
        <div class="section-title">{{ section_name }}</div>
        {% if rows %}
        <table>
            <thead>
                <tr>
                    <th>No.</th>
                    {% for key, label in columns %}
                    <th>{{ label }}</th>
                    {% endfor %}
                </tr>
            </thead>
            <tbody>
                {% for row in rows %}
                <tr>
                    <td>{{ loop.index }}</td>
                    {% for key, label in columns %}
                    <td>{{ row.get(key, placeholder) if row.get(key, placeholder) not in (None, "") else placeholder }}</td>
                    {% endfor %}
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% else %}
        <div class="no-data">No Data Available</div>
        {% endif %}
    </div>
    {% endfor %}
</body>
</html>
""", trim_blocks=True, lstrip_blocks=True)
