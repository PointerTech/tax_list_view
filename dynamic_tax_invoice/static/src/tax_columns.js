import { onWillStart, onMounted, onPatched } from "@odoo/owl";
import { RelationalModel } from "@web/model/relational_model/relational_model";
import { browser } from "@web/core/browser/browser";
import { patch } from "@web/core/utils/patch";
import { formatMonetary } from "@web/views/fields/formatters";
import { ListRenderer } from "@web/views/list/list_renderer";

const amountField = "document_tax_amounts";
const taxColumnType = "document_tax_amount";

patch(ListRenderer.prototype, {
    setup() {
        super.setup();
        const hasTaxColumns = this.props.archInfo.columns.some(
            (column) => column.name === amountField
        );
        if (hasTaxColumns) {
            onMounted(() => this.renderTaxHeadings());
            onPatched(() => this.renderTaxHeadings());
            onWillStart(async () => {
                try {
                    this.documentTaxes = await this.orm.call(
                        "account.tax", "get_document_tax_columns"
                    );
                } catch (error) {
                    // Keep the standard list usable if tax metadata cannot be read.
                    this.documentTaxes = [];
                    console.warn("Unable to load dynamic tax columns", error);
                }
            });
        }
    },

    processAllColumn(columns, list) {
        const originalColumns = super.processAllColumn(columns, list);
        const visibleColumns = [];
        for (const column of originalColumns) {
            if (column.name !== amountField || !this.documentTaxes) {
                visibleColumns.push(column);
                continue;
            }
            // Replace the hidden amount field with one optional column per tax.
            for (const tax of this.documentTaxes) {
                const name = `document_tax_${tax.id}`;
                visibleColumns.push({
                    id: name,
                    name,
                    label: tax.name,
                    type: taxColumnType,
                    taxIds: tax.tax_ids,
                    optional: "hide",
                    column_invisible: "False",
                });
            }
        }
        return visibleColumns;
    },

    computeOptionalActiveFields() {
        const fields = super.computeOptionalActiveFields();
        const saved = (browser.localStorage.getItem(this.keyOptionalFields) || "").split(",");
        for (const column of this.allColumns) {
            if (column.type === taxColumnType) {
                fields[column.name] = saved.includes(column.name);
            }
        }
        return fields;
    },

    renderTaxHeadings() {
        const table = this.tableRef?.el?.tHead
            ? this.tableRef.el
            : this.rootRef?.el?.querySelector("table.o_list_table");
        const header = table?.tHead?.rows[0];
        if (!header) return;

        // Rebuild only our headings after any list renderer update.
        header.querySelectorAll(".dynamic-tax-heading").forEach(node => node.remove());
        header.querySelectorAll("[data-dynamic-tax-sort]").forEach(cell => {
            cell.removeAttribute("data-dynamic-tax-sort");
            cell.removeAttribute("aria-sort");
        });
        const dataRow = table.querySelector("tbody tr.o_data_row");
        const offset = this.hasSelectors ? 1 : 0;
        const list = this.props.list;
        const order = list.orderBy?.[0];
        const canSort = !list.isGrouped && !list.model.useSampleModel
            && !this.editedRecord && typeof list.sortBy === "function";

        this.columns.forEach((column, index) => {
            if (column.type !== taxColumnType) return;

            // Prefer the actual rendered tax cell to account for different
            // invoice renderers and their additional columns.
            const bodyCell = dataRow?.querySelector(`td[name="${column.name}"]`);
            const cell = header.cells[bodyCell?.cellIndex ?? (index + offset)];
            if (!cell) return;

            const active = order?.name === column.name && !list.isGrouped;
            const button = document.createElement("button");
            button.type = "button";
            button.className = "dynamic-tax-heading btn btn-link text-reset p-0 border-0 d-flex align-items-center justify-content-end gap-1 w-100 text-decoration-none fw-semibold";
            button.title = canSort ? `Sort by ${column.label}` : column.label;
            button.disabled = !canSort;
            if (!cell.textContent.trim()) {
                const label = document.createElement("span");
                label.className = "text-truncate";
                label.textContent = column.label;
                button.appendChild(label);
            }
            const icon = document.createElement("i");
            icon.className = "fa " + (active ? (order.asc ? "fa-sort-asc" : "fa-sort-desc") : "fa-sort");
            icon.setAttribute("aria-hidden", "true");
            button.setAttribute("aria-label", `Sort by ${column.label}`);
            button.appendChild(icon);
            cell.dataset.dynamicTaxSort = column.name;
            cell.setAttribute("aria-sort", active ? (order.asc ? "ascending" : "descending") : "none");
            button.addEventListener("click", event => {
                event.preventDefault();
                event.stopPropagation();
                if (canSort) list.sortBy(column.name);
            });
            cell.appendChild(button);
        });
    },

    getDocumentTaxAmount(column, record) {
        const amounts = record.data[amountField] || {};
        let total = 0;
        let hasTax = false;
        for (const taxId of column.taxIds) {
            if (taxId in amounts) {
                total += amounts[taxId];
                hasTax = true;
            }
        }
        return hasTax ? formatMonetary(total, { data: record.data }) : "";
    },
});

// Tax amounts are sortable for individual documents, not aggregate groups.
patch(RelationalModel.prototype, {
    _webReadGroup(config, cache) {
        if (["account.move", "sale.order"].includes(config.resModel)) {
            const orderBy = (config.orderBy || []).filter(
                item => !/^document_tax_[0-9]+$/.test(item.name)
            );
            return super._webReadGroup({ ...config, orderBy }, cache);
        }
        return super._webReadGroup(config, cache);
    },
});
