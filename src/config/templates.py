# formatting templates for report types
#  HTML_REPORT_TEMPLATE

from jinja2 import Template

# Machine column key -> display label, per docs/report_spec.md "Table Layout".
COLUMN_LABELS = {
    "product_name": "Product Name",
    "strategy_structure": "Strategy Structure",
    "nav_date": "NAV Date",
    "one_day_return": "1-Day Return",
    "five_day_return": "5-Day Return",
    "twenty_day_return": "20-Day Return",
    "ytd_return": "YTD Return",
    "max_drawdown": "Max Drawdown",
    "annualized_return": "Annualized Return",
}

# Columns whose values are signed percentages - used purely for green/red
# styling in the email; must stay in sync with normalizer.PERCENT_COLUMNS.
PERCENT_KEYS = {
    "one_day_return",
    "five_day_return",
    "twenty_day_return",
    "ytd_return",
    "max_drawdown",
    "annualized_return",
}

# Renders the Daily Performance Report per docs/report_spec.md:
# one table per section (consistent column layout), row numbering
# restarts each section, empty sections still show their heading,
# missing values fall back to the configured placeholder.
#
# Styling: clean corporate-blue theme. Signed percentage columns are
# color-coded (green = negative, red = positive, grey = placeholder) via
# PERCENT_KEYS, injected below as a template global so report_formatter.py
# doesn't need to know about presentation-only concerns.
HTML_REPORT_TEMPLATE = Template("""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ report_title }}</title>
    <style>
        body {
            font-family: -apple-system, "Segoe UI", Arial, "Microsoft YaHei", "SimSun", "Noto Sans CJK SC", sans-serif;
            margin: 0;
            padding: 0;
            background: #eef1f6;
            color: #1f2937;
        }
        .wrapper { max-width: 900px; margin: 0 auto; padding: 24px 16px; }
        .card {
            background: #ffffff;
            border-radius: 10px;
            overflow: hidden;
            border: 1px solid #dde3ee;
        }
        .header {
            background: #1e4fd8;
            background: linear-gradient(135deg, #1e4fd8 0%, #1740ad 100%);
            color: #ffffff;
            padding: 28px 32px;
        }
        .header .title { font-size: 21px; font-weight: 700; letter-spacing: 0.2px; }
        .header .subtitle { margin-top: 6px; font-size: 13px; color: #cdd9ff; }
        .metadata {
            display: block;
            font-size: 12px;
            color: #6b7280;
            padding: 14px 32px;
            border-bottom: 1px solid #e5e9f2;
            background: #f7f9fc;
        }
        .metadata span { margin-right: 18px; }
        .metadata b { color: #374151; }
        .body { padding: 8px 32px 28px 32px; }
        .section { margin-top: 26px; }
        .section-title {
            font-size: 16px;
            font-weight: 700;
            color: #1e4fd8;
            padding-left: 10px;
            border-left: 3px solid #1e4fd8;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }
        .structure-block { margin-top: 14px; }
        .structure-title {
            font-size: 13px;
            font-weight: 600;
            color: #374151;
            margin: 0 0 6px 2px;
        }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 9px 10px; font-size: 13px; text-align: left; }
        thead th {
            background: #f1f4fa;
            color: #4b5563;
            font-size: 10.5px;
            text-transform: uppercase;
            letter-spacing: 0.3px;
            border-bottom: 2px solid #dde3ee;
        }
        tbody tr { border-bottom: 1px solid #edf0f6; }
        tbody tr:nth-child(even) { background: #f9fafc; }
        tbody tr:hover { background: #f0f4ff; }
        td.num-pos { color: #c62839; font-weight: 600; }
        td.num-neg { color: #0a7d3d; font-weight: 600; }
        td.num-flat { color: #9aa2b1; }
        .no-data {
            padding: 14px 10px;
            color: #9aa2b1;
            font-style: italic;
            font-size: 13px;
            background: #f9fafc;
            border-radius: 6px;
        }
        .footer {
            padding: 18px 32px 26px 32px;
            font-size: 11.5px;
            color: #9aa2b1;
            text-align: center;
        }
        .footer a { color: #1e4fd8; text-decoration: none; }
    </style>
</head>
<body>
    <div class="wrapper">
        <div class="card">
            <div class="header">
                <div class="title">{{ report_title }}</div>
                <div class="subtitle">Report Date: {{ report_date }}</div>
            </div>
            <div class="metadata">
                <span><b>Generated</b> {{ generation_date }}</span>
                <span><b>Spec</b> v{{ spec_version }}</span>
                <span><b>Full detail</b> attached as PDF</span>
            </div>
            <div class="body">
                {% for section_name, structures in sections %}
                <div class="section">
                    <div class="section-title">{{ section_name }}</div>
                    {% if structures %}
                    {% for structure_name, rows in structures.items() %}
                    <div class="structure-block">
                        <div class="structure-title">{{ structure_name }}</div>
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
                                    {% set val = row.get(key, placeholder) %}
                                    {% set val = val if val not in (None, "") else placeholder %}
                                    {% if key in percent_keys and val != placeholder and val.startswith('-') %}
                                    <td class="num-neg">{{ val }}</td>
                                    {% elif key in percent_keys and val != placeholder %}
                                    <td class="num-pos">{{ val }}</td>
                                    {% elif key in percent_keys %}
                                    <td class="num-flat">{{ val }}</td>
                                    {% else %}
                                    <td>{{ val }}</td>
                                    {% endif %}
                                    {% endfor %}
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                    {% endfor %}
                    {% else %}
                    <div class="no-data">No Data Available</div>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            <div class="footer">
                Automatically generated by Mini Reporter &middot; do not reply to this email
            </div>
        </div>
    </div>
</body>
</html>
""", trim_blocks=True, lstrip_blocks=True)

# Presentation-only lookup used by the template above; not part of the
# render context passed in by report_formatter.py.
HTML_REPORT_TEMPLATE.globals["percent_keys"] = PERCENT_KEYS
