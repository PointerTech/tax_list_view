{
    "name": "Dynamic Tax and Sales Invoice Numbers",
    "version": "19.0.1.3.0",
    "category": "Sales",
    "summary": "Optional tax columns and clickable invoice numbers",
    "depends": ["account", "sale", "web"],
    "data": ["views/document_views.xml"],
    "assets": {
        "web.assets_backend": [
            "dynamic_tax_invoice/static/src/tax_columns.js",
            "dynamic_tax_invoice/static/src/tax_columns.xml",
            "dynamic_tax_invoice/static/src/invoice_links.js",
            "dynamic_tax_invoice/static/src/invoice_links.xml",
        ],
    },
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
