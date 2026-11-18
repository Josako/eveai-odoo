/** @odoo-module */

/**
 * evie_actions field widget (odoo-capsule-actions).
 *
 * Form binding of the reusable ``EvieCapsuleActions`` component: renders
 * the configured Evie data capsule actions for the record's capsule type
 * as a compact Actions dropdown (matching the Evie admin client).
 *
 * When Evie reports the run finished, this widget waits until Odoo has a
 * freshly synced terminal ``x_evie_action_status`` (DONE/FAILED), then
 * reloads the form once. No timed guess refreshes.
 *
 * Usage in a form view:
 *     <field name="x_evie_action_status" widget="evie_actions"
 *            options="{'capsule_type': 'CRM_LEAD'}"/>
 */

import { Component, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { EvieCapsuleActions } from "@evie_base/js/evie_capsule_actions";

const TERMINAL_ACTION_STATUSES = new Set(["DONE", "FAILED"]);
const STATUS_POLL_MS = 2000;
/** Stop watching if the sync never arrives; do not reload on timeout. */
const STATUS_POLL_MAX_MS = 5 * 60 * 1000;

export class EvieActionsField extends Component {
    static template = "evie_base.EvieActionsField";
    static components = { EvieCapsuleActions };
    static props = {
        ...standardFieldProps,
        capsuleType: { type: String },
        capsuleIdField: { type: String, optional: true },
        stacked: { type: Boolean, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.evieRefresh = useService("evie_refresh");
        this.actionProgress = useService("evie_action_progress");
        this.state = useState({ awaitingResult: false });
        this._settleGeneration = 0;
        this._sleepTimer = null;
        this._evieRefreshUnsubscribe = this.evieRefresh.subscribe((payload) => {
            const record = this.props.record;
            if (
                !record?.resId
                || !this.evieRefresh.matches(payload, {
                    resModel: record.resModel,
                    resId: record.resId,
                    scopes: ["record", "actions", "documents", "urls"],
                })
            ) {
                return;
            }
            // Real result landed — one reload, cancel any in-flight wait.
            this._settleGeneration += 1;
            this.state.awaitingResult = false;
            void this._reloadRecord();
        });
        onWillUnmount(() => {
            this._evieRefreshUnsubscribe?.();
            this._settleGeneration += 1;
            this.state.awaitingResult = false;
            if (this._sleepTimer) {
                clearTimeout(this._sleepTimer);
                this._sleepTimer = null;
            }
        });
    }

    /** Fallback only when no Documents widget is showing the placeholder. */
    get syncWaitingText() {
        const record = this.props.record;
        const progress = record?.resId
            ? this.actionProgress.get(record.resModel, record.resId)
            : null;
        if (progress?.label) {
            return _t("%s is running — check Documents below for new results.", progress.label);
        }
        return _t("Waiting for Evie to sync the result into this view…");
    }

    get showFieldWaiting() {
        // Prefer the Documents placeholder; only show here while syncing
        // after settle if progress was already cleared.
        return this.state.awaitingResult;
    }

    _isStale(generation) {
        return generation !== this._settleGeneration;
    }

    _sleep(ms, generation) {
        return new Promise((resolve) => {
            if (this._sleepTimer) {
                clearTimeout(this._sleepTimer);
            }
            this._sleepTimer = setTimeout(() => {
                this._sleepTimer = null;
                resolve(this._isStale(generation));
            }, ms);
        });
    }

    async _reloadRecord() {
        const record = this.props.record;
        if (!record?.resId) {
            return false;
        }
        try {
            if (typeof record.load === "function") {
                await record.load();
                return true;
            }
            if (typeof record.model?.root?.load === "function") {
                await record.model.root.load();
                return true;
            }
        } catch {
            // Soft-fail: focus / navigation can still refresh.
        }
        return false;
    }

    /** Server-side status + write_date (not the possibly-stale form cache). */
    async _readResultSnapshot() {
        const record = this.props.record;
        if (!record?.resId) {
            return null;
        }
        try {
            const rows = await this.orm.silent.read(
                record.resModel,
                [record.resId],
                [this.props.name, "write_date"],
            );
            const row = rows?.[0];
            if (!row) {
                return null;
            }
            return {
                status: String(row[this.props.name] || "").trim().toUpperCase(),
                writeDate: String(row.write_date || "").trim(),
            };
        } catch {
            return null;
        }
    }

    /**
     * Wait until Odoo holds a synced terminal result for *this* run.
     * - No status field → ready immediately (single reload).
     * - Status still busy → wait until DONE/FAILED.
     * - Status already DONE/FAILED → wait until write_date advances (new
     *   sync write), so a leftover terminal from a previous run does not
     *   trigger a premature reload.
     */
    async _waitForSyncedResult(generation) {
        const baseline = await this._readResultSnapshot();
        if (this._isStale(generation)) {
            return false;
        }
        if (!baseline || !baseline.status) {
            return true;
        }

        const started = Date.now();
        let sawNonTerminal = !TERMINAL_ACTION_STATUSES.has(baseline.status);

        while (!this._isStale(generation) && Date.now() - started < STATUS_POLL_MAX_MS) {
            const aborted = await this._sleep(STATUS_POLL_MS, generation);
            if (aborted || this._isStale(generation)) {
                return false;
            }
            const current = await this._readResultSnapshot();
            if (this._isStale(generation)) {
                return false;
            }
            if (!current) {
                return false;
            }
            if (!TERMINAL_ACTION_STATUSES.has(current.status)) {
                sawNonTerminal = true;
                continue;
            }
            const newerWrite =
                Boolean(current.writeDate)
                && Boolean(baseline.writeDate)
                && current.writeDate > baseline.writeDate;
            // Fresh terminal after a busy phase, or a new sync write of DONE/FAILED.
            if (sawNonTerminal || newerWrite) {
                return true;
            }
        }
        return false;
    }

    /**
     * Evie finished: wait for the synced answer on this record, then reload once.
     */
    async onSettled() {
        const generation = ++this._settleGeneration;
        this.state.awaitingResult = true;
        try {
            const ready = await this._waitForSyncedResult(generation);
            if (!ready || this._isStale(generation)) {
                return;
            }
            await this._reloadRecord();
        } finally {
            if (!this._isStale(generation)) {
                this.state.awaitingResult = false;
            }
        }
    }
}

export const evieActionsField = {
    component: EvieActionsField,
    supportedOptions: [
        {
            label: "Evie capsule type",
            name: "capsule_type",
            type: "string",
        },
        {
            label: "Field holding the Evie capsule id",
            name: "capsule_id_field",
            type: "string",
        },
        {
            label: "Stacked layout (deprecated)",
            name: "stacked",
            type: "boolean",
        },
    ],
    extractProps: ({ options }) => ({
        capsuleType: options.capsule_type || "",
        capsuleIdField: options.capsule_id_field || "x_evie_capsule_id",
        stacked: options.stacked === true,
    }),
};

registry.category("fields").add("evie_actions", evieActionsField);
