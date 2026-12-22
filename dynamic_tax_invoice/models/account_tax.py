from collections import Counter

from odoo import api, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    @api.model
    def get_document_tax_columns(self):
        """Build the column menu from sales taxes visible in the current companies."""
        taxes = self.search([("type_tax_use", "=", "sale")], order="sequence, id")
        duplicates = Counter(taxes.mapped("name"))
        return [{
            "id": tax.id,
            "tax_ids": tax.flatten_taxes_hierarchy().ids,
            "name": f"{tax.name} ({tax.company_id.display_name}, #{tax.id})"
                if duplicates[tax.name] > 1 else tax.name,
        } for tax in taxes]
