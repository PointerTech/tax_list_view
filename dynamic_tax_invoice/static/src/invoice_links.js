import { registry } from "@web/core/registry";
import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class InvoiceLinks extends Component {
    static template = "dynamic_tax_invoice.InvoiceLinks";
    static props = { ...standardFieldProps };

    setup() {
        this.action = useService("action");
    }

    get invoices() {
        return this.props.record.data[this.props.name] || [];
    }

    openInvoice(ev, id) {
        ev.preventDefault();
        ev.stopPropagation();
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "account.move",
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("fields").add("dynamic_tax_invoice_links", {
    component: InvoiceLinks,
    supportedTypes: ["json"],
});
