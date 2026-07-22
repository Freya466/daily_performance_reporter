# Report Specification

## Purpose

This document defines the business specification for the Daily Performance Report.

It describes:

- the expected report structure
- report sections
- column definitions
- ordering rules
- presentation requirements
- business validation rules

This document is implementation-independent.

It specifies **what** the report should contain, not **how** it is generated.

---

# Specification Version

Current Version: **3.0**

Future modifications to report content should increment the specification version.

Examples include:

- adding columns
- removing columns
- changing section ordering
- introducing new report sections

Historical reports should always remain interpretable against the specification version used to generate them.

---

# Report Purpose

The Daily Performance Report provides a standardized summary of product performance for internal stakeholders.

The report is intended to provide a consistent daily snapshot of portfolio performance across configured investment strategies.

---

# Report Structure

The report consists of one or more independent Product Strategy sections.

Each Product Strategy section is a title chunk containing one or more
Strategy Structure mini-tables. Every mini-table within a section uses the
same column structure.

All sections should be rendered using a consistent visual style, with the
Product Strategy title visually more prominent than the Strategy Structure
titles nested under it.

---

# Report Sections

The default report consists of the following sections grouped by product strategy.

| Display Order | Section Name |
|---------------|--------------|
| 1 | 事件驱动 |
| 2 | 指数增强 |
| 3 | 混合策略 |

The list of sections should be configurable.

Sections may be added or removed without changing the overall report structure.

Sections are derived from each product's Product Strategy classification.
If the data source produces a Product Strategy value that is not one of the
configured sections above, the reporting system creates an additional
section for it rather than discarding the data. Such auto-created sections
are appended after the configured sections, and are ordered alphabetically
(pinyin order for Chinese values) relative to one another. Within each
section, products are further split into Strategy Structure mini-tables per
"Row Ordering" below.

---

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

# Column Definitions

| Column | Description |
|----------|-------------|
| No. | Sequential row number within the mini-table |
| Product Name | Display name of the product |
| NAV Date | Date corresponding to the reported NAV |
| 1-Day Return | Daily return provided by the data source |
| 5-Day Return | Five-day cumulative return |
| 20-Day Return | Twenty-day cumulative return |
| YTD Return | Year-to-date return |
| Max Drawdown | Maximum historical drawdown |
| Annualized Return | Annualized return |

The reporting system does not calculate these values.

All metric values originate from the configured data source.

---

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

---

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

---

# Empty Sections

If a configured Product Strategy section contains no products (i.e. it has
no Strategy Structure mini-tables):

- the section title should still be displayed
- an empty table or "No Data Available" placeholder may be rendered

The behaviour should remain consistent across all output formats.

---

# Missing Values

If a value is unavailable:

- the report should display a consistent placeholder
- placeholders should be configurable
- missing values should never alter table structure

Example placeholders include:

- —
- N/A
- Empty

---

# Report Metadata

Every generated report should include metadata.

Recommended metadata includes:

- Report Title
- Generation Date
- Report Date
- Specification Version

Presentation of metadata may vary by output format.

---

# Business Validation Rules

The report should satisfy the following business rules.

## Section Consistency

Every section must use the same column structure.

---

## Column Consistency

Columns must appear in the defined order.

---

## Product Uniqueness

A product should appear at most once within a section.

Duplicate handling is defined by the Processing Layer.

---

## Stable Ordering

Reports generated from identical input data should produce identical ordering.

---

## Specification Compliance

Every generated report should conform to this specification.

Changes to report content should be reflected by updating the specification version.

---

# Future Extensions

The report specification is intentionally extensible.

Future enhancements may include:

- additional report sections
- additional performance metrics
- benchmark comparisons
- summary statistics
- charts and visualizations
- conditional formatting
- footnotes
- multilingual reports

Future additions should preserve compatibility with the existing specification whenever practical.

---

# Ownership

The Report Specification represents the business contract between stakeholders and the reporting system.

Changes to this document should be reviewed before implementation.

Implementation should always follow the specification—not the other way around.