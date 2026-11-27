/** @odoo-module */

/**
 * Read-only lead sent-document history, loaded from successful Evie email
 * deliveries. The component never mints links or changes document relations.
 */

import { Component, onWillStart, onWillUpdateProps, useExternalListener, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatDateTime } from "@web/core/l10n/dates";
import { _t } from "@web/core/l10n/translation";
import { sprintf } from "@web/core/utils/strings";
import { engagementPillClass } from "./evie_engagement";

const { DateTime } = luxon;

export class EvieSentDocuments extends Component {
    static template = "evie_base.EvieSentDocuments";
    static props = {
        resModel: String,
        resId: { type: [Number, Boolean], optional: true },
        capsuleIdField: { type: String, optional: true },
        refreshKey: { optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            loaded: false,
            ok: true,
            linked: true,
            documents: [],
        });
        this.loading = false;
        onWillStart(() => this.load(this.props));
        onWillUpdateProps((next) => {
            if (next.refreshKey !== this.props.refreshKey
                    || next.resModel !== this.props.resModel
                    || next.resId !== this.props.resId) {
                return this.load(next);
            }
        });
        useExternalListener(window, "focus", () => this.load(this.props));
    }

    async load(props) {
        if (this.loading || !props.resId) {
            return;
        }
        this.loading = true;
        try {
            const result = await this.orm.silent.call(
                "evie.sent.documents", "get_documents",
                [props.resModel, props.resId, props.capsuleIdField || "x_evie_capsule_id"]);
            this.state.ok = result.ok;
            this.state.linked = result.linked;
            this.state.documents = result.documents || [];
        } catch {
            this.state.ok = false;
            this.state.documents = [];
        } finally {
            this.state.loaded = true;
            this.loading = false;
        }
    }

    sendCountLabel(document) {
        const count = Number(document.send_count) || 0;
        return count === 1 ? _t("1 email") : _t("%s emails", count);
    }

    clickCountLabel(document) {
        const count = Number(document.view_count) || 0;
        return count === 1 ? _t("1 click") : _t("%s clicks", count);
    }

    clicksClass(document) {
        return engagementPillClass(document?.view_count);
    }

    formatDate(value) {
        if (!value) {
            return "";
        }
        const parsed = DateTime.fromISO(value, { zone: "utc" });
        return parsed.isValid ? formatDateTime(parsed) : "";
    }

    sourceLabel(source) {
        return source.activity_subject || sprintf(_t("Activity %s"), source.activity_id);
    }
}

export class EvieSentDocumentsWidget extends Component {
    static template = "evie_base.EvieSentDocumentsWidget";
    static components = { EvieSentDocuments };
    static props = {
        record: Object,
        capsuleIdField: { type: String, optional: true },
        readonly: { type: Boolean, optional: true },
    };

    get refreshKey() {
        const data = this.props.record?.data || {};
        const capsuleField = this.props.capsuleIdField || "x_evie_capsule_id";
        return `${data[capsuleField] || ""}:${data.x_evie_action_status || ""}`;
    }
}

export const evieSentDocumentsWidget = {
    component: EvieSentDocumentsWidget,
    extractProps: ({ attrs }) => ({
        capsuleIdField: attrs.capsule_id_field,
    }),
};

registry.category("view_widgets").add("evie_sent_documents", evieSentDocumentsWidget);
