from collections import defaultdict

from odoo import api, fields, models

from .tax_sort import tax_order_sql


class AccountMove(models.Model):
    _inherit = "account.move"

    document_tax_amounts = fields.Json(compute="_compute_document_tax_amounts", store=True)

    @api.depends("move_type", "line_ids.amount_currency", "line_ids.tax_line_id")
    def _compute_document_tax_amounts(self):
        for move in self:
            amounts = defaultdict(float)
            for line in move.line_ids.filtered("tax_line_id"):
                amounts[str(line.tax_line_id.id)] += move.direction_sign * line.amount_currency
            move.document_tax_amounts = dict(amounts)

    def _order_field_to_sql(self, alias, field_name, direction, nulls, query):
        tax_order = tax_order_sql(self, alias, field_name, direction, nulls, query)
        if tax_order is not None:
            return tax_order
        return super()._order_field_to_sql(
            alias, field_name, direction, nulls, query
        )

    def _tax_display_amount(self, tax_id):
        self.ensure_one()
        tax = self.env["account.tax"].browse(tax_id).exists()
        amounts = self.document_tax_amounts or {}
        return sum(amounts.get(str(child.id), 0.0) for child in tax.flatten_taxes_hierarchy())
