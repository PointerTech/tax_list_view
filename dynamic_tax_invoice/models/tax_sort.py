import re

from odoo.tools import SQL


def tax_order_sql(model, alias, field_name, direction, nulls, query):
    """Translate the synthetic tax column name into a numeric SQL ordering."""
    match = re.fullmatch(r"document_tax_([0-9]+)", field_name)
    if not match:
        return None

    tax = model.env["account.tax"].with_context(active_test=False).search([
        ("id", "=", int(match.group(1))),
        ("type_tax_use", "=", "sale"),
    ], limit=1)
    if not tax:
        return SQL("NULL::numeric %s %s", direction, nulls)

    field_sql = model._field_to_sql(alias, "document_tax_amounts", query)
    amounts = [
        SQL("COALESCE((%s ->> %s)::numeric, 0)", field_sql, str(tax_id))
        for tax_id in tax.flatten_taxes_hierarchy().ids
    ]
    total = SQL(" + ").join(amounts) if amounts else SQL("0::numeric")
    if hasattr(query, "_order_groupby"):
        query._order_groupby.append(total)
    return SQL("(%s) %s %s", total, direction, nulls)
