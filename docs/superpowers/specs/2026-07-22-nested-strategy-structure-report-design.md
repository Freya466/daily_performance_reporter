# Design: Nested Strategy-Structure Report Layout

## Purpose

Currently each report section (grouped by Product Strategy: 事件驱动, 指数增强,
混合策略) is a single flat table, with rows clustered by Strategy Structure
(打板, 强势股, 衍生品复合策略, ...) via sort order alone — the cluster boundary
is invisible except for the Strategy Structure column value repeating.

This change makes the Strategy Structure clustering visually explicit: each
Product Strategy section becomes a title chunk containing one mini-table per
Strategy Structure value present in that section. The Strategy Structure
column is removed from the table body since it's now the mini-table's
heading.

## Scope

Affects: `src/data/normalizer.py`, `src/config/report.yaml`,
`src/config/templates.py`, `docs/report_spec.md`, `README.md`.

Not affected: `src/formatter/report_formatter.py` (passes `sections` through
structurally unchanged — just now nested one level deeper), `dashboard/app.py`
(renders archived HTML/PDF files as-is, doesn't touch report structure),
`src/formatter/... PDFFormatter` (still converts whatever HTML it's given).

## Data Structure Change

`DataNormalizer.normalize()` currently returns:

```python
{"report_date": ..., "sections": {"事件驱动": [row, row, ...], ...}}
```

It will return one level deeper:

```python
{
    "report_date": ...,
    "sections": {
        "事件驱动": {
            "打板": [row, row, ...],
            "强势股": [row, ...],
        },
        "指数增强": { ... },
        ...
    },
}
```

Build order:
1. Group rows into Product Strategy buckets exactly as today (configured
   `section_ordering` first, then pinyin-sorted extras, `未分类` fallback for
   blank/missing product_strategy) — unchanged.
2. Within each Product Strategy bucket, group rows into Strategy Structure
   buckets: pinyin-sorted by structure name, with a trailing `未分类` bucket
   for rows with missing/blank `strategy_structure` (reuses the same fallback
   label already used for missing product_strategy).
3. Within each Strategy Structure bucket, sort by `nav_date` ascending
   (furthest-past first), blank/missing nav_date sorts last — unchanged
   logic, just now scoped to the inner bucket instead of the whole section.

Dedup-by-product-name stays scoped to the whole Product Strategy section (a
product must appear once per section, same as today), applied before the
structure-bucketing split.

`_row_sort_key` goes away as a single flat key; sorting is now driven by the
two-level grouping instead of a composite tuple.

## Config Change (`report.yaml`)

Remove `strategy_structure` from `visible_columns` and `column_ordering` —
it's no longer a table cell, it's the mini-table heading. `product_name`
becomes the first data column. No other config keys change.

## Template Change (`templates.py`)

Nest a second loop inside the existing per-section block:

```
{% for section_name, structures in sections %}
  <div class="section">
    <div class="section-title">{{ section_name }}</div>       <!-- 16px -->
    {% if structures %}
      {% for structure_name, rows in structures.items() %}
        <div class="structure-block">
          <div class="structure-title">{{ structure_name }}</div>  <!-- 13px -->
          <table>...</table>   <!-- No. resets via loop.index inside this loop -->
        </div>
      {% endfor %}
    {% else %}
      <div class="no-data">No Data Available</div>
    {% endif %}
  </div>
{% endfor %}
```

CSS additions/changes:
- `.section-title`: font-size bumped 14px → 16px (still bold, blue
  left-border, uppercase, unchanged otherwise).
- `.structure-title` (new): font-size 13px, font-weight 600, color #374151,
  no left-border, `margin: 14px 0 6px 2px` — visually subordinate to
  `.section-title` but still a clear label above its table.
- Each mini-table keeps existing `table`/`th`/`td` styling as-is.

Row numbering: `{{ loop.index }}` now refers to the innermost (row) loop, so
it naturally resets at 1 for every mini-table — matches the "reset per
mini-table" decision.

Empty-section behavior unchanged: if a Product Strategy section has zero
products, `structures` is an empty dict, `{% if structures %}` is falsy, and
"No Data Available" renders under the (still-shown) section title — same as
today.

## Spec Document Changes (`docs/report_spec.md`)

Bump to **v3.0** (structural change: section ordering / table layout
change). Rewrite:

- **Report Structure**: sections are now two-level — a Product Strategy
  title chunk containing one or more Strategy Structure mini-tables.
- **Table Layout**: remove `Strategy Structure` row (col 3); renumber
  remaining columns 2-9. Table layout applies per mini-table, not per
  section.
- **Row Ordering**: reframe as a two-level grouping (Product Strategy →
  Strategy Structure → nav_date ascending) rather than "cluster within a
  flat table."
- **Row Numbering**: numbering resets at the start of every Strategy
  Structure mini-table (not once per Product Strategy section). Update the
  worked example to show 打板/强势股 sub-numbering under 事件驱动.
- **Empty Sections**: clarify it's the Product Strategy title chunk that
  still renders with "No Data Available" when it has zero mini-tables.

## README.md Changes

Update the "Report formatting > Overview" bullets (lines 94-100) to describe
the two-level layout instead of "3 tables, clusters within each table":
strategy type is now a title chunk, strategy structure is a mini-table
under it, mini-table rows still ordered by nav_date ascending.

## Edge Cases

- A Strategy Structure value that only appears in one Product Strategy
  section produces exactly one mini-table there — no cross-section
  leakage, matches current per-section scoping.
- 未分类 can appear at two levels (missing product_strategy → 未分类
  section; missing strategy_structure → 未分类 mini-table within a normal
  section). These are independent and can both appear in the same report.
