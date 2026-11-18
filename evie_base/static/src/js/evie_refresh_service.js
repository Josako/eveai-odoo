/** @odoo-module */

/**
 * Shared Evie refresh bus (odoo-evie-refresh).
 *
 * Evie (or Odoo hooks) broadcasts ``evie_refresh/changed`` when a real
 * result lands for a record. Open forms and Evie widgets subscribe once
 * and reload only when the payload matches what they are showing —
 * no timed guess refreshes.
 */

import { registry } from "@web/core/registry";

export const BUS_CHANNEL = "evie_refresh";
export const BUS_TYPE = "evie_refresh/changed";

/**
 * True when the payload targets this open record / capsule.
 * Empty matcher fields are treated as wildcards.
 */
export function matchesEvieRefresh(payload, { resModel, resId, capsuleId, scopes } = {}) {
    if (!payload || typeof payload !== "object") {
        return false;
    }
    if (resModel && payload.res_model && payload.res_model !== resModel) {
        return false;
    }
    if (resId != null && payload.res_id != null && Number(payload.res_id) !== Number(resId)) {
        return false;
    }
    if (
        capsuleId != null
        && payload.capsule_id != null
        && Number(payload.capsule_id) !== Number(capsuleId)
    ) {
        return false;
    }
    if (scopes?.length) {
        const incoming = Array.isArray(payload.scopes) ? payload.scopes : [];
        if (incoming.length && !scopes.some((scope) => incoming.includes(scope))) {
            return false;
        }
    }
    return true;
}

export const evieRefreshService = {
    dependencies: ["bus_service"],

    start(env, { bus_service }) {
        const listeners = new Set();
        let debounceTimer = null;
        const pending = [];

        function flush() {
            debounceTimer = null;
            const batch = pending.splice(0, pending.length);
            if (!batch.length) {
                return;
            }
            // Coalesce identical record keys so one result does not thrash UIs.
            const seen = new Set();
            for (const payload of batch) {
                const key = `${payload?.res_model || ""}:${payload?.res_id || ""}:${(payload?.scopes || []).join(",")}`;
                if (seen.has(key)) {
                    continue;
                }
                seen.add(key);
                for (const listener of listeners) {
                    try {
                        listener(payload);
                    } catch {
                        // Listener failures must not break the bus fan-out.
                    }
                }
            }
        }

        bus_service.addChannel(BUS_CHANNEL);
        bus_service.subscribe(BUS_TYPE, (payload) => {
            pending.push(payload);
            if (debounceTimer) {
                clearTimeout(debounceTimer);
            }
            debounceTimer = setTimeout(flush, 250);
        });
        bus_service.start();

        return {
            /**
             * Subscribe to Evie result-ready events.
             * Returns an unsubscribe function.
             */
            subscribe(listener) {
                if (typeof listener !== "function") {
                    return () => {};
                }
                listeners.add(listener);
                return () => listeners.delete(listener);
            },
            matches: matchesEvieRefresh,
        };
    },
};

registry.category("services").add("evie_refresh", evieRefreshService);
