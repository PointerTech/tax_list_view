from collections import defaultdict

from odoo import api, fields, models

from .tax_sort import tax_order_sql
from odoo.exceptions import AccessError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    document_tax_amounts = fields.Json(compute="_compute_document_tax_amounts", store=True)
    invoice_number = fields.Char(
        string="Invoice Number",
        compute="_compute_invoice_number",
        search="_search_invoice_number",
    )
    invoice_links = fields.Json(
        string="Invoice Number",
        compute="_compute_invoice_number",
    )

    @api.depends(lambda self: [
        "order_line.tax_ids" if "tax_ids" in self.env["sale.order.line"]._fields
        else "order_line.tax_id",
        "order_line.price_subtotal", "order_line.price_tax",
        "currency_id", "company_id", "payment_term_id",
    ])
    def _compute_document_tax_amounts(self):
        taxes = self.env["account.tax"]
        for order in self:
            priced_lines = order.order_line.filtered(lambda line: not line.display_type)
            lines = [line._prepare_base_line_for_taxes_computation()
                     for line in priced_lines]
            lines += order._dynamic_tax_discount_lines(priced_lines)
            taxes._add_tax_details_in_base_lines(lines, order.company_id)
            taxes._round_base_lines_tax_details(lines, order.company_id)
            amounts = defaultdict(float)
            for line in lines:
                for detail in line["tax_details"]["taxes_data"]:
                    amounts[str(detail["tax"].id)] += detail["tax_amount_currency"]
            order.document_tax_amounts = dict(amounts)

    def _dynamic_tax_discount_lines(self, priced_lines):
        """Match Odoo's mixed early-payment tax discount without newer sale helpers."""
        self.ensure_one()
        term = self.payment_term_id
        if not (
            getattr(term, "early_discount", False)
            and getattr(term, "early_pay_discount_computation", None) == "mixed"
            and getattr(term, "discount_percentage", 0)
        ):
            return []
        taxes = self.env["account.tax"]
        currency = self.currency_id or self.company_id.currency_id
        lines = []
        for line in priced_lines:
            amount = line.price_subtotal * term.discount_percentage / 100
            line_taxes = line.tax_ids if "tax_ids" in line._fields else line.tax_id
            discount_taxes = line_taxes.flatten_taxes_hierarchy().filtered(
                lambda tax: tax.amount_type != "fixed"
            )
            common = {
                "record": self, "quantity": 1.0, "currency_id": currency,
                "sign": 1, "special_mode": "total_excluded",
                "special_type": "early_payment",
            }
            lines.append(taxes._prepare_base_line_for_taxes_computation(
                price_unit=-amount, tax_ids=discount_taxes, **common
            ))
            lines.append(taxes._prepare_base_line_for_taxes_computation(
                price_unit=amount, **common
            ))
        return lines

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


    @api.depends("invoice_ids.name", "invoice_ids.state", "invoice_ids.move_type")
    @api.depends_context("uid")
    def _compute_invoice_number(self):
        Move = self.env["account.move"]
        candidate_ids = self.sudo().invoice_ids.ids
        try:
            visible = Move.search([
                ("id", "in", candidate_ids),
                ("move_type", "=", "out_invoice"),
                ("state", "=", "posted"),
            ], order="id")
        except AccessError:
            visible = Move.browse()
        for order in self:
            linked_ids = set(order.sudo().invoice_ids.ids)
            invoices = visible.filtered(lambda inv: inv.id in linked_ids)
            order.invoice_number = ", ".join(invoices.mapped("name")) or False
            order.invoice_links = [
                {"id": inv.id, "name": inv.name} for inv in invoices
            ]

    def _search_invoice_number(self, operator, value):
        if operator not in ("ilike", "like", "=", "=ilike", "=like"):
            return NotImplemented
        try:
            invoices = self.env["account.move"].search([
                ("name", operator, value),
                ("move_type", "=", "out_invoice"),
                ("state", "=", "posted"),
            ])
        except AccessError:
            return [("id", "=", False)]
        return [("invoice_ids", "in", invoices.ids)]
