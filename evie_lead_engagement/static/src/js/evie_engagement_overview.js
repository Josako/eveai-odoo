/** @odoo-module */

/** Compact canonical-knowledge overview backed only by local Odoo mirrors. */

import { Component, onWillStart, onWillUpdateProps, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { FormViewDialog } from "@web/views/view_dialogs/form_view_dialog";

export const ENGAGEMENT_FILTERS = Object.freeze([
    { key: "ALL", label: _t("All dimensions") },
    { key: "spin", label: "SPIN" },
    { key: "bant", label: "BANT" },
    { key: "meddpicc", label: "MEDDPICC" },
]);

export function engagementStatusPresentation(status) {
    const statuses = {
        CONFIRMED: {
            label: _t("Confirmed"), icon: "fa-check-circle", tone: "confirmed",
            explanation: _t("Current and supported by evidence."),
        },
        PARTIAL: {
            label: _t("Partial"), icon: "fa-adjust", tone: "partial",
            explanation: _t("Some knowledge is available, but gaps remain."),
        },
        CONTRADICTED: {
            label: _t("Contradicted"), icon: "fa-exclamation-triangle", tone: "contradicted",
            explanation: _t("Conflicting evidence needs review."),
        },
        STALE: {
            label: _t("Stale"), icon: "fa-clock-o", tone: "stale",
            explanation: _t("Verify whether this knowledge is still current."),
        },
        UNKNOWN: {
            label: _t("Unknown"), icon: "fa-question-circle", tone: "unknown",
            explanation: _t("No reliable knowledge yet."),
        },
        NOT_RELEVANT: {
            label: _t("Not relevant"), icon: "fa-minus-circle", tone: "not-relevant",
            explanation: _t("Intentionally excluded for this lead."),
        },
    };
    return statuses[status] || {
        ...statuses.UNKNOWN,
        explanation: _t("This status is not recognised. Treat the knowledge as unknown."),
    };
}

export function orderedKnowledgeItems(items, selectedFilter = "ALL") {
    return items.filter((item) => (
        selectedFilter === "ALL" || (item.framework_keys || []).includes(selectedFilter)
    )).sort((left, right) => {
        const leftOrder = Number.isInteger(left.dimension_order) ? left.dimension_order : 10000;
        const rightOrder = Number.isInteger(right.dimension_order) ? right.dimension_order : 10000;
        return leftOrder - rightOrder
            || (left.dimension_key || "").localeCompare(right.dimension_key || "")
            || left.id - right.id;
    });
}

export class EvieEngagementOverview extends Component {
    static template = "evie_lead_engagement.EvieEngagementOverview";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.dialog = useService("dialog");
        this.state = useState({
            loading: true,
            error: "",
            plan: null,
            items: [],
            selectedFilter: "ALL",
        });
        onWillStart(() => this.load());
        onWillUpdateProps((nextProps) => {
            if (nextProps.record.resId !== this.props.record.resId) {
                return this.load(nextProps);
            }
        });
    }

    get filters() {
        return ENGAGEMENT_FILTERS;
    }

    get visibleItems() {
        return orderedKnowledgeItems(this.state.items, this.state.selectedFilter);
    }

    statusFor(item) {
        return engagementStatusPresentation(item.status);
    }

    labelFor(item) {
        return item.dimension_label || item.dimension_key || _t("Knowledge dimension");
    }

    tileLabel(item) {
        const status = this.statusFor(item);
        return _t("Open %s: %s. %s", this.labelFor(item), status.label, status.explanation);
    }

    selectFilter(key) {
        this.state.selectedFilter = key;
    }

    openKnowledge(item) {
        this.dialog.add(FormViewDialog, {
            resModel: "lead.engagement.knowledge",
            resId: item.id,
            title: this.labelFor(item),
            context: { active_test: false },
            onRecordSaved: async () => {
                await this.load();
            },
        });
    }

    async load(props = this.props) {
        const resId = props.record.resId;
        if (!resId) {
            this.state.plan = null;
            this.state.items = [];
            this.state.loading = false;
            return;
        }
        this.state.loading = true;
        this.state.error = "";
        try {
            let plans;
            if (props.record.resModel === "lead.engagement.plan") {
                plans = await this.orm.silent.read(
                    "lead.engagement.plan", [resId],
                    ["current_intention", "intention_context", "status", "active"]);
            } else {
                plans = await this.orm.silent.searchRead(
                    "lead.engagement.plan",
                    [["lead_id", "=", resId], ["active", "=", true]],
                    ["current_intention", "intention_context", "status", "active"],
                    { limit: 1 });
            }
            const plan = plans[0] || null;
            this.state.plan = plan;
            if (!plan) {
                this.state.items = [];
                return;
            }
            this.state.items = await this.orm.silent.searchRead(
                "lead.engagement.knowledge",
                [["engagement_plan_id", "=", plan.id], ["active", "=", true]],
                ["dimension_key", "dimension_label", "dimension_order", "framework_keys", "status"],
                { limit: 100 });
        } catch (error) {
            console.error("Could not load local engagement mirrors", error);
            this.state.error = _t(
                "Could not refresh customer knowledge. The available Odoo data is unchanged. Try again.");
        } finally {
            this.state.loading = false;
        }
    }
}

export const evieEngagementOverview = {
    component: EvieEngagementOverview,
};

registry.category("fields").add("evie_engagement_overview", evieEngagementOverview);
