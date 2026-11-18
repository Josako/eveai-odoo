/** @odoo-module */

/**
 * Reload the open form when Evie broadcasts a matching result-ready event.
 * Skips dirty forms so in-progress edits are not wiped.
 */

import { onMounted, onWillUnmount } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";
import { matchesEvieRefresh } from "@evie_base/js/evie_refresh_service";

patch(FormController.prototype, {
    setup() {
        super.setup(...arguments);
        this._evieRefreshUnsubscribe = null;
        onMounted(() => {
            const service = this.env.services.evie_refresh;
            if (!service) {
                return;
            }
            this._evieRefreshUnsubscribe = service.subscribe((payload) => {
                this._onEvieRefresh(payload);
            });
        });
        onWillUnmount(() => {
            this._evieRefreshUnsubscribe?.();
            this._evieRefreshUnsubscribe = null;
        });
    },

    _onEvieRefresh(payload) {
        const record = this.model?.root;
        if (!record?.resId || record.isDirty) {
            return;
        }
        if (
            !matchesEvieRefresh(payload, {
                resModel: record.resModel,
                resId: record.resId,
                scopes: ["record", "actions", "documents", "urls", "transcript"],
            })
        ) {
            return;
        }
        if (typeof record.load === "function") {
            void record.load();
        }
    },
});
