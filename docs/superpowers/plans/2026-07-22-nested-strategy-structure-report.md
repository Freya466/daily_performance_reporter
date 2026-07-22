# Nested Strategy-Structure Report Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn each Product Strategy section (事件驱动/指数增强/混合策略) into a title
chunk containing one mini-table per Strategy Structure value present in it,
instead of one flat table with Strategy Structure as a repeated column value.

**Architecture:** `DataNormalizer.normalize()` groups rows two levels deep
(Product Strategy -> Strategy Structure -> nav_date-ordered rows) instead of
one. `report.yaml` drops `strategy_structure` from the visible column list.
The Jinja template in `templates.py` gets a second nested loop: an outer
`.section-title` per Product Strategy, an inner `.structure-title` + `<table>`
per Strategy Structure, with row numbering (`loop.index`) now scoped to the
inner loop so it resets per mini-table.

**Tech Stack:** Python 3.10+, Jinja2, PyYAML, pypinyin. Tests use the
stdlib `unittest` module (no test framework is currently installed in
`.venv`; do not add pytest as a new dependency for this change).

## Global Constraints

- Strategy Structure clusters are pinyin-alphabetical (e.g. 打板 before 强势股
  before 衍生品复合策略), per `docs/report_spec.md`.
- Rows within a Strategy Structure cluster are ordered by `nav_date`
  ascending (furthest-past first); missing/blank `nav_date` sorts last.
- Rows with missing/blank `strategy_structure` form a trailing `未分类`
  cluster (same fallback label already used for missing `product_strategy`).
- Row numbering (`No.` column) resets to 1 at the start of every Strategy
  Structure mini-table.
- A Product Strategy section with zero products still renders its title
  with "No Data Available" underneath (no mini-tables).
- Dedup-by-`product_name` stays scoped to the whole Product Strategy
  section (applied before splitting into structure clusters), same as
  today.
- Design reference: `docs/superpowers/specs/2026-07-22-nested-strategy-structure-report-design.md`.

---

### Task 1: Nested grouping in DataNormalizer

**Files:**
- Modify: `src/data/normalizer.py`
- Test: `tests/data/test_normalizer.py` (new)

**Interfaces:**
- Consumes: `src.config.get_report_config()["section_ordering"]` (list of
  str, unchanged), `src.data.data_source.DataSource().fetch_raw_data()`
  (existing fixture, unchanged) for test input.
- Produces: `DataNormalizer().normalize(raw_data)` now returns
  `{"report_date": str, "sections": {section_name: {structure_name: [row, ...]}}}`
  — one dict-nesting level deeper than before. Task 2 and Task 3 consume
  this nested `sections` shape.

- [ ] **Step 1: Write the failing test**

Create `tests/__init__.py`, `tests/data/__init__.py` (empty files, so
`unittest discover` can import the package), and
`tests/data/test_normalizer.py`:

```python
# tests/__init__.py
```

```python
# tests/data/__init__.py
```

```python
# tests/data/test_normalizer.py
import unittest
from unittest.mock import patch

from src.data.data_source import DataSource
from src.data.normalizer import DataNormalizer

REPORT_CONFIG = {"section_ordering": ["事件驱动", "指数增强", "混合策略"]}


class TestDataNormalizerNestedGrouping(unittest.TestCase):
    def setUp(self):
        patcher = patch("src.data.normalizer.get_report_config", return_value=REPORT_CONFIG)
        self.addCleanup(patcher.stop)
        patcher.start()
        self.result = DataNormalizer().normalize(DataSource().fetch_raw_data())

    def test_section_order_configured_then_pinyin_extras(self):
        self.assertEqual(
            list(self.result["sections"].keys()),
            ["事件驱动", "指数增强", "混合策略", "另类策略", "债券策略"],
        )

    def test_empty_configured_section_has_no_structure_clusters(self):
        self.assertEqual(self.result["sections"]["混合策略"], {})

    def test_structure_clusters_pinyin_ordered_with_uncategorized_trailing(self):
        structures = self.result["sections"]["事件驱动"]
        self.assertEqual(list(structures.keys()), ["打板", "强势股", "未分类"])

    def test_rows_within_structure_cluster_ordered_by_nav_date_ascending(self):
        daban_rows = self.result["sections"]["事件驱动"]["打板"]
        self.assertEqual(
            [row["product_name"] for row in daban_rows],
            ["Gamma Fund", "Beta Fund"],
        )
        self.assertEqual([row["nav_date"] for row in daban_rows], ["2026-07-01", "2026-07-14"])

    def test_duplicate_product_name_deduped_before_clustering(self):
        daban_rows = self.result["sections"]["事件驱动"]["打板"]
        gamma_rows = [row for row in daban_rows if row["product_name"] == "Gamma Fund"]
        self.assertEqual(len(gamma_rows), 1)
        self.assertEqual(gamma_rows[0]["nav_date"], "2026-07-01")

    def test_missing_structure_falls_back_to_uncategorized_cluster(self):
        uncategorized_rows = self.result["sections"]["事件驱动"]["未分类"]
        self.assertEqual([row["product_name"] for row in uncategorized_rows], ["Delta Fund"])

    def test_single_row_structure_cluster(self):
        structures = self.result["sections"]["指数增强"]
        self.assertEqual(list(structures.keys()), ["衍生品复合策略"])
        self.assertEqual(
            [row["product_name"] for row in structures["衍生品复合策略"]],
            ["Epsilon Fund"],
        )

    def test_auto_appended_sections_each_get_their_own_structure_clusters(self):
        self.assertEqual(
            [row["product_name"] for row in self.result["sections"]["另类策略"]["打板"]],
            ["Zeta Fund"],
        )
        self.assertEqual(
            [row["product_name"] for row in self.result["sections"]["债券策略"]["打板"]],
            ["Eta Fund"],
        )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.data.test_normalizer -v`
Expected: FAIL/ERROR — `self.result["sections"]["事件驱动"]` is currently a
flat list, not a dict, so e.g. `test_structure_clusters_pinyin_ordered_with_uncategorized_trailing`
fails with something like `AttributeError: 'list' object has no attribute 'keys'`.

- [ ] **Step 3: Write minimal implementation**

Replace `src/data/normalizer.py` with:

```python
# normalizes raw data into a consistent format for reporting
#
# Groups the flat product list into sections by product_strategy (configured
# order from report.yaml first, any unrecognized values auto-appended after,
# pinyin-sorted among themselves), then within each section clusters rows by
# strategy_structure (pinyin-alphabetical, missing/blank trailing as a
# "未分类" cluster) and orders each cluster by nav_date ascending. See
# docs/report_spec.md "Row Ordering".

from collections import defaultdict

from pypinyin import lazy_pinyin

from src.config import get_report_config

# Columns whose values are percentages already (as scraped) - just need
# consistent 2-decimal-place formatting and a trailing "%".
PERCENT_COLUMNS = {
    "one_day_return",
    "five_day_return",
    "twenty_day_return",
    "ytd_return",
    "max_drawdown",
    "annualized_return",
}


class DataNormalizer:
    # Fallback bucket for rows with a missing/blank product_strategy (or,
    # nested one level down, a missing/blank strategy_structure) - kept
    # visible as its own auto-appended group rather than silently dropped.
    _UNCATEGORIZED_LABEL = "未分类"

    def normalize(self, raw_data: dict) -> dict:
        configured_sections = get_report_config()["section_ordering"]

        cleaned_rows = [self._clean_row(row) for row in raw_data.get("products", [])]

        grouped = defaultdict(list)
        for row in cleaned_rows:
            key = row.get("product_strategy") or self._UNCATEGORIZED_LABEL
            grouped[key].append(row)

        ordered_sections = {}
        for name in configured_sections:
            ordered_sections[name] = grouped.pop(name, [])
        for name in sorted(grouped.keys(), key=lambda k: lazy_pinyin(k)):
            ordered_sections[name] = grouped[name]

        sections = {
            name: self._cluster_by_structure(rows)
            for name, rows in ordered_sections.items()
        }

        return {
            "report_date": raw_data.get("report_date"),
            "sections": sections,
        }

    def _cluster_by_structure(self, rows: list) -> dict:
        """Dedup a section's rows by product_name, then split into
        strategy_structure clusters (pinyin-ordered, "未分类" trailing),
        each internally sorted by nav_date ascending."""
        deduped = self._dedup_by_product_name(rows)

        structure_groups = defaultdict(list)
        for row in deduped:
            key = row.get("strategy_structure") or self._UNCATEGORIZED_LABEL
            structure_groups[key].append(row)

        ordered_structure_names = sorted(
            (name for name in structure_groups if name != self._UNCATEGORIZED_LABEL),
            key=lambda k: lazy_pinyin(k),
        )
        if self._UNCATEGORIZED_LABEL in structure_groups:
            ordered_structure_names.append(self._UNCATEGORIZED_LABEL)

        return {
            name: sorted(structure_groups[name], key=self._nav_date_key)
            for name in ordered_structure_names
        }

    def _clean_row(self, row: dict) -> dict:
        cleaned = {
            key: value.strip() if isinstance(value, str) else value
            for key, value in row.items()
        }
        for column in PERCENT_COLUMNS:
            if column in cleaned:
                cleaned[column] = self._format_percent(cleaned[column])
        return cleaned

    @staticmethod
    def _dedup_by_product_name(rows: list) -> list:
        seen_products = set()
        deduped = []
        for row in rows:
            product_name = row.get("product_name")
            if product_name in seen_products:
                continue
            seen_products.add(product_name)
            deduped.append(row)
        return deduped

    @staticmethod
    def _nav_date_key(row: dict):
        nav_date = row.get("nav_date")
        return (1, "") if not nav_date else (0, nav_date)

    @staticmethod
    def _format_percent(value):
        if value is None:
            return value
        if isinstance(value, str):
            number_str = value.strip().rstrip("%").strip()
            if not number_str:
                return value
            try:
                number = float(number_str)
            except ValueError:
                return value
        elif isinstance(value, (int, float)):
            number = float(value)
        else:
            return value
        return f"{number:.2f}%"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.data.test_normalizer -v`
Expected: `OK` (8 tests pass).

- [ ] **Step 5: Commit**

```bash
git add src/data/normalizer.py tests/__init__.py tests/data/__init__.py tests/data/test_normalizer.py
git commit -m "feat: nest DataNormalizer output by strategy structure within each section"
```

---

### Task 2: Drop Strategy Structure column from report config

**Files:**
- Modify: `src/config/report.yaml`
- Test: `tests/config/test_report_config.py` (new)

**Interfaces:**
- Consumes: nothing new.
- Produces: `get_report_config()["visible_columns"]` and
  `["column_ordering"]` no longer contain `"strategy_structure"`;
  `get_report_config()["version"]` is `"3.0"`. Task 3's end-to-end HTML
  test relies on `strategy_structure` being absent from the rendered
  column headers.

- [ ] **Step 1: Write the failing test**

Create `tests/config/__init__.py` (empty) and `tests/config/test_report_config.py`:

```python
# tests/config/__init__.py
```

```python
# tests/config/test_report_config.py
import unittest

from src.config import get_report_config


class TestReportConfigColumns(unittest.TestCase):
    def test_strategy_structure_not_in_visible_columns(self):
        self.assertNotIn("strategy_structure", get_report_config()["visible_columns"])

    def test_strategy_structure_not_in_column_ordering(self):
        self.assertNotIn("strategy_structure", get_report_config()["column_ordering"])

    def test_product_name_is_first_column(self):
        cfg = get_report_config()
        self.assertEqual(cfg["column_ordering"][0], "product_name")
        self.assertEqual(cfg["visible_columns"][0], "product_name")

    def test_version_bumped_to_3_0(self):
        self.assertEqual(get_report_config()["version"], "3.0")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.config.test_report_config -v`
Expected: FAIL — `strategy_structure` is currently present in both lists
and version is currently `"2.0"`.

- [ ] **Step 3: Write minimal implementation**

Replace `src/config/report.yaml` with:

```yaml
title: Daily Performance Report
version: "3.0"
section_ordering:
  - 事件驱动
  - 指数增强
  - 混合策略
visible_columns:
  - product_name
  - nav_date
  - one_day_return
  - five_day_return
  - twenty_day_return
  - ytd_return
  - max_drawdown
  - annualized_return
column_ordering:
  - product_name
  - nav_date
  - one_day_return
  - five_day_return
  - twenty_day_return
  - ytd_return
  - max_drawdown
  - annualized_return
placeholder_values: "-"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.config.test_report_config -v`
Expected: `OK` (4 tests pass).

- [ ] **Step 5: Commit**

```bash
git add src/config/report.yaml tests/config/__init__.py tests/config/test_report_config.py
git commit -m "feat: remove Strategy Structure column, bump report spec to v3.0"
```

---

### Task 3: Nested mini-table template rendering

**Files:**
- Modify: `src/config/templates.py`
- Test: `tests/formatter/test_report_formatter.py` (new)

**Interfaces:**
- Consumes: `DataNormalizer().normalize(...)` nested `sections` shape from
  Task 1, `get_report_config()` (with Task 2's column list) via
  `HTMLFormatter.generate(normalized_data)` in
  `src/formatter/report_formatter.py` (unchanged file — it already just
  forwards `normalized_data["sections"]` into the template context as-is,
  so no edit needed there).
- Produces: `HTML_REPORT_TEMPLATE.render(context)` output containing one
  `.structure-title` block + one `<table>` per Strategy Structure, row
  numbering restarting at 1 per table, and no "Strategy Structure" header
  cell.

- [ ] **Step 1: Write the failing test**

Create `tests/formatter/__init__.py` (empty) and
`tests/formatter/test_report_formatter.py`:

```python
# tests/formatter/__init__.py
```

```python
# tests/formatter/test_report_formatter.py
import re
import unittest
from unittest.mock import patch

from src.data.data_source import DataSource
from src.data.normalizer import DataNormalizer
from src.formatter.report_formatter import HTMLFormatter

REPORT_CONFIG = {
    "title": "Daily Performance Report",
    "version": "3.0",
    "section_ordering": ["事件驱动", "指数增强", "混合策略"],
    "visible_columns": [
        "product_name", "nav_date", "one_day_return", "five_day_return",
        "twenty_day_return", "ytd_return", "max_drawdown", "annualized_return",
    ],
    "column_ordering": [
        "product_name", "nav_date", "one_day_return", "five_day_return",
        "twenty_day_return", "ytd_return", "max_drawdown", "annualized_return",
    ],
    "placeholder_values": "-",
}


class TestHTMLFormatterNestedMiniTables(unittest.TestCase):
    def setUp(self):
        normalizer_patcher = patch("src.data.normalizer.get_report_config", return_value=REPORT_CONFIG)
        formatter_patcher = patch("src.formatter.report_formatter.get_report_config", return_value=REPORT_CONFIG)
        self.addCleanup(normalizer_patcher.stop)
        self.addCleanup(formatter_patcher.stop)
        normalizer_patcher.start()
        formatter_patcher.start()

        normalized = DataNormalizer().normalize(DataSource().fetch_raw_data())
        self.html = HTMLFormatter().generate(normalized).decode("utf-8")

    def test_no_strategy_structure_column_header(self):
        self.assertNotIn("Strategy Structure", self.html)

    def test_structure_titles_present_for_each_cluster(self):
        for label in ("打板", "强势股", "未分类", "衍生品复合策略"):
            self.assertIn(f'<div class="structure-title">{label}</div>', self.html)

    def test_section_title_still_present(self):
        self.assertIn('<div class="section-title">事件驱动</div>', self.html)

    def test_empty_section_still_shows_no_data_available(self):
        section_start = self.html.index('<div class="section-title">混合策略</div>')
        next_section_start = self.html.index('<div class="section-title">', section_start + 1)
        section_html = self.html[section_start:next_section_start]
        self.assertIn("No Data Available", section_html)

    def test_row_numbering_resets_per_mini_table(self):
        # 事件驱动 > 打板 has 2 rows (Gamma, Beta) and 强势股 has 1 row (Alpha);
        # each mini-table's first <td> must start back at 1.
        daban_start = self.html.index('<div class="structure-title">打板</div>')
        qiangshigu_start = self.html.index('<div class="structure-title">强势股</div>')
        daban_table = self.html[daban_start:qiangshigu_start]
        row_numbers = re.findall(r"<td>(\d+)</td>", daban_table)
        self.assertEqual(row_numbers[0], "1")

        weifenlei_start = self.html.index('<div class="structure-title">未分类</div>', qiangshigu_start)
        qiangshigu_table = self.html[qiangshigu_start:weifenlei_start]
        row_numbers = re.findall(r"<td>(\d+)</td>", qiangshigu_table)
        self.assertEqual(row_numbers[0], "1")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.formatter.test_report_formatter -v`
Expected: FAIL — the current template has no `.structure-title` divs at
all, so `test_structure_titles_present_for_each_cluster` fails first.

- [ ] **Step 3: Write minimal implementation**

In `src/config/templates.py`, change the `.section-title` font-size and add
a `.structure-title` rule (insert right after the existing `.section-title`
block, around line 90):

```python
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
```

Replace the body loop (from `{% for section_name, rows in sections %}`
through its matching `{% endfor %}`, currently lines 137-175) with:

```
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
```

(`sections` items are now `(section_name, {structure_name: [rows]})` pairs
per Task 1 — `{% if structures %}` is falsy for an empty dict, same as it
was for an empty list, so the empty-section branch keeps working
unchanged.)

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.formatter.test_report_formatter -v`
Expected: `OK` (5 tests pass).

- [ ] **Step 5: Commit**

```bash
git add src/config/templates.py tests/formatter/__init__.py tests/formatter/test_report_formatter.py
git commit -m "feat: render strategy-structure mini-tables nested under each section title"
```

---

### Task 4: Update report_spec.md and README.md

**Files:**
- Modify: `docs/report_spec.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: nothing (docs only).
- Produces: nothing consumed by other tasks — this is the terminal task.

- [ ] **Step 1: Bump spec version and rewrite Report Structure**

In `docs/report_spec.md`, change line 24 from `Current Version: **2.0**` to
`Current Version: **3.0**`.

Replace the "Report Structure" section (lines 47-55) with:

```markdown
# Report Structure

The report consists of one or more independent Product Strategy sections.

Each Product Strategy section is a title chunk containing one or more
Strategy Structure mini-tables. Every mini-table within a section uses the
same column structure.

All sections should be rendered using a consistent visual style, with the
Product Strategy title visually more prominent than the Strategy Structure
titles nested under it.

---
```

- [ ] **Step 2: Update Report Sections wording**

In `docs/report_spec.md`, in the "Report Sections" section (around line
57-77), change the paragraph after the table from "The default report
consists of the following sections grouped by product strategy." context —
after the existing table (unchanged) and "The list of sections should be
configurable." paragraph, update the last paragraph (lines 71-76) to:

```markdown
Sections are derived from each product's Product Strategy classification.
If the data source produces a Product Strategy value that is not one of the
configured sections above, the reporting system creates an additional
section for it rather than discarding the data. Such auto-created sections
are appended after the configured sections, and are ordered alphabetically
(pinyin order for Chinese values) relative to one another. Within each
section, products are further split into Strategy Structure mini-tables per
"Row Ordering" below.
```

- [ ] **Step 3: Rewrite Table Layout to remove Strategy Structure column**

Replace the "Table Layout" section (lines 80-98) with:

```markdown
# Table Layout

Each Strategy Structure mini-table uses the following column layout.

| Order | Column |
|--------|---------|
| 1 | No. |
| 2 | Product Name |
| 3 | NAV Date |
| 4 | 1-Day Return |
| 5 | 5-Day Return |
| 6 | 20-Day Return |
| 7 | YTD Return |
| 8 | Max Drawdown |
| 9 | Annualized Return |

Every mini-table must use the same column ordering. Strategy Structure is
not a column - it is the mini-table's heading (see "Report Structure").

---
```

- [ ] **Step 4: Update Column Definitions to drop Strategy Structure row**

In `docs/report_spec.md`, in the "Column Definitions" table (around line
101-114), delete the `| Strategy Structure | Strategy structure
classification |` row.

- [ ] **Step 5: Rewrite Row Ordering as a two-level grouping**

Replace the "Row Ordering" section (lines 122-136) with:

```markdown
# Row Ordering

Products within each Product Strategy section follow a deterministic
two-level grouping:

1. Rows are first clustered by Strategy Structure value into separate
   mini-tables. Mini-tables are ordered alphabetically; for Chinese values
   this means pinyin alphabetical order (e.g. 打板 before 强势股 before
   衍生品复合策略), not raw character/codepoint order.
2. Within each Strategy Structure mini-table, rows are ordered by NAV Date
   ascending - the furthest-past date first, the most recent date last.
3. Rows with a missing or blank Strategy Structure are grouped into a
   single trailing "未分类" mini-table, after all named mini-tables. Rows
   with a missing or blank NAV Date sort last within their mini-table.

Alternative ordering strategies may be configured in future.
```

- [ ] **Step 6: Rewrite Row Numbering to reset per mini-table**

Replace the "Row Numbering" section (lines 140-168) with:

```markdown
# Row Numbering

Each Strategy Structure mini-table maintains its own numbering sequence.

Example:

```
事件驱动

  打板
  1
  2

  强势股
  1
  2
  3

指数增强

  衍生品复合策略
  1
  2
```

Numbering resets at the beginning of every mini-table.
```

- [ ] **Step 7: Update Empty Sections wording**

In `docs/report_spec.md`, in the "Empty Sections" section (around line
172-179), change "If a configured section contains no products:" bullet
list's first line context to clarify it's the Product Strategy title chunk:

```markdown
# Empty Sections

If a configured Product Strategy section contains no products (i.e. it has
no Strategy Structure mini-tables):

- the section title should still be displayed
- an empty table or "No Data Available" placeholder may be rendered

The behaviour should remain consistent across all output formats.
```

- [ ] **Step 8: Update README.md overview bullets**

In `README.md`, replace lines 94-100 (the "Products are organized by:"
bullet list) with:

```markdown
Products are organized by:

- Split into 3 title chunks grouped by strategy type: 事件驱动 , 混合策略, 指数增强

- Within each title chunk, split into mini-tables by strategy structure, ordered alphabetically: 打板, 强势股, 衍生品复合策略, etc.

- Within each strategy structure mini-table, order via nav dates, from furthest in the past to most recent.
```

- [ ] **Step 9: Read both files back and check for stale references**

Run: `grep -n "Strategy Structure classification\|grouped by strategy type: " docs/report_spec.md README.md`
Expected: no output referencing a Strategy Structure *column* remains in
`docs/report_spec.md` (mentions of "Strategy Structure" as a mini-table
heading/grouping concept are correct and expected to remain).

- [ ] **Step 10: Commit**

```bash
git add docs/report_spec.md README.md
git commit -m "docs: describe nested strategy-structure mini-table layout, bump spec to v3.0"
```
