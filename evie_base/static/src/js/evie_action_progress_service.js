/** @odoo-module */

/**
 * Shared in-flight Evie action progress (odoo-evie-action-progress).
 *
 * Set as soon as an action is accepted; cleared when ``evie_refresh`` says
 * a real result landed for that record. Documents (and similar) widgets
 * read this to show a placeholder where the result will appear.
 */

import { reactive } from "@odoo/owl";
import { registry } from "@web/core/registry";

function recordKey(resModel, resId) {
    if (!resModel || resId == null || resId === false) {
        return "";
    }
    return `${resModel}:${Number(resId)}`;
}

export const evieActionProgressService = {
    dependencies: ["evie_refresh"],

    start(env, { evie_refresh }) {
        const state = reactive({
            /** @type {Record<string, {label: string, actionType: string, resModel: string, resId: number}>} */
            entries: {},
        });

        function get(resModel, resId) {
            const key = recordKey(resModel, resId);
            return key ? state.entries[key] || null : null;
        }

        function set(resModel, resId, { label = "", actionType = "" } = {}) {
            const key = recordKey(resModel, resId);
            if (!key) {
                return;
            }
            state.entries = {
                ...state.entries,
                [key]: {
                    label: String(label || "").trim(),
                    actionType: String(actionType || "").trim(),
                    resModel,
                    resId: Number(resId),
                },
            };
        }

        function clear(resModel, resId) {
            const key = recordKey(resModel, resId);
            if (!key || !(key in state.entries)) {
                return;
            }
            const next = { ...state.entries };
            delete next[key];
            state.entries = next;
        }

        // Result landed → drop the placeholder.
        evie_refresh.subscribe((payload) => {
            if (!payload?.res_model || payload.res_id == null) {
                return;
            }
            clear(payload.res_model, payload.res_id);
        });

        return { state, get, set, clear };
    },
};

registry.category("services").add("evie_action_progress", evieActionProgressService);
