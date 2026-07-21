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

Current Version: **2.0**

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

The report consists of one or more independent sections.

Each section contains a table of products following the same column structure.

All sections should be rendered using a consistent visual style.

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
(pinyin order for Chinese values) relative to one another.

---

# Table Layout

Each report section uses the following column layout.

| Order | Column |
|--------|---------|
| 1 | No. |
| 2 | Product Name |
| 3 | Strategy Structure |
| 4 | NAV Date |
| 5 | 1-Day Return |
| 6 | 5-Day Return |
| 7 | 20-Day Return |
| 8 | YTD Return |
| 9 | Max Drawdown |
| 10 | Annualized Return |

Every section must use the same column ordering.

---

# Column Definitions

| Column | Description |
|----------|-------------|
| No. | Sequential row number within the section |
| Product Name | Display name of the product |
| Strategy Structure | Strategy structure classification |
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

Rows within each section should follow a deterministic ordering:

1. Rows are first clustered by Strategy Structure value. Clusters are ordered
   alphabetically; for Chinese values this means pinyin alphabetical order
   (e.g. 打板 before 强势股 before 衍生品复合策略), not raw character/codepoint
   order.
2. Within each Strategy Structure cluster, rows are ordered by NAV Date
   ascending - the furthest-past date first, the most recent date last.
3. Rows with a missing or blank Strategy Structure are grouped into a single
   trailing cluster, after all named clusters. Rows with a missing or blank
   NAV Date sort last within their cluster.

Alternative ordering strategies may be configured in future.

---

# Row Numbering

Each report section maintains its own numbering sequence.

Example:

```
事件驱动

1
2
3
...

指数增强 

1
2
3
...

混合策略

1
2
...
```

Numbering resets at the beginning of every section.

---

# Empty Sections

If a configured section contains no products:

- the section heading should still be displayed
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