# Dynamic Tax and Sales Invoice Numbers

Odoo 19.0 addon. Requires only the standard Accounting, Sales and Web modules.
No custom invoice module, third-party addon, external Python package, or npm installation is needed.

## Installation
1. Extract the ZIP into the Odoo custom addons path. The folder must be named
   `dynamic_tax_invoice`, with `__manifest__.py` directly inside it.
2. Restart Odoo, activate developer mode and update the Apps list.
3. Remove the default Apps filter if necessary, then search for and install **Dynamic Tax and Sales Invoice Numbers**. If it is already installed,
   upgrade it instead. Back up the database and existing addon before upgrading.
4. Refresh the browser to load the updated backend assets.

Do not run the previous separate invoice tax, sales tax or sales invoice-number
addons alongside this combined addon on the same database, as they can add
duplicate columns. Uninstall those old addons via Odoo before removing their
folders, after checking their dependents.

## Verify
- Open Sales > Quotations and Sales Orders. The Invoice Number column shows
  links to posted customer invoices the logged-in user can read; draft orders
  without a posted invoice show an empty cell. Search by an invoice number.
- In these lists and the customer invoice list, use the optional-columns menu
  to enable configured sales taxes. Check an order and invoice with multiple
  taxes, including a grouped tax and different currencies.
- Add a new sales tax, reload the list, and verify that its optional column appears.
- No invoice PDF layout changes are made.

This package is for Odoo 19; other major releases require a compatibility check.

## Older Odoo 19 builds
The Sales tax implementation does not require the newer `_get_priced_lines`
or `_add_base_lines_for_early_payment_discount` sale.order helpers. It handles
either tax_ids or tax_id field names. The standard account tax calculation
engine is still required.

If installation reports missing `is_exact_move_duplicate` on account.move,
inspect the database's existing Accounting views and the checkout used by the
running Odoo service. A stale standard view must be resynced by upgrading the
standard Accounting module on a backed-up test copy using the matching Odoo
source. This addon does not add a dummy field, disable duplicate invoice
detection, or edit core views behind the administrator's back.

## Tax column sorting
Tax headings are generated for both Sales and customer invoices, including
the invoice upload list. Click a tax heading to sort numerically ascending,
descending, then return to the default order. Sorting applies to the entire
filtered document list, not just a visible page. Grouped lists keep their normal
group ordering. Amounts are ordered in their own document currencies, matching
the displayed values; use a currency filter for like-for-like comparisons.

This upgrade stores computed tax amounts in the database to enable efficient
sorting. Back up the database before upgrading; existing documents will be
recomputed when installing/updating the stored field.
