/** @odoo-module */

/**
 * Reusable Evie capsule actions component (odoo-capsule-actions).
 *
 * Renders the configured Evie data capsule actions for a capsule type as
 * buttons, discovered live from the Evie platform — action definitions are
 * never hardcoded here — with specialist selection and running-state
 * feedback. Two modes:
 *
 * - Static (``status`` given, no ``resModel``/``resId``): discovery per
 *   capsule type (cached server-side); the running state matches each
 *   action's ``busy_statuses`` against the given status value. Used by the
 *   ``evie_actions`` field widget, where the form record carries the status.
 * - Live (``resModel`` + ``resId``): discovery scoped to the record's
 *   capsule (applicable actions only, each with its live ``running`` flag),
 *   polled while an action runs and refreshed when the window regains
 *   focus. Usable in any component, with no bound status field.
 *
 * Renders as a compact Actions dropdown (same pattern as the Evie admin
 * capsule detail actions menu), sectioned by YAML ``ui_group``.
 *
 * ``onSettled`` is called when an action is finished from the UI's point
 * of view: immediately for accepted actions that are not left running,
 * and (live mode) when a previously running action ends. Hosts should
 * reload the surrounding record/view there so new content appears without
 * a manual page refresh. While a background action is in flight,
 * ``evie_action_progress`` holds the label so Documents (and similar)
 * can show a placeholder where the result will land — not under this
 * menu. When Evie is unreachable the component degrades to an
 * unobtrusive placeholder.
 */

import { Component, onMounted, onWillStart, onWillUnmount, onWillUpdateProps, reactive, useExternalListener, useRef, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { sprintf } from "@web/core/utils/strings";
import { EvieEmailDeliveryDialog } from "@evie_base/js/evie_email_delivery_dialog";

const POLL_INTERVAL_MS = 3000;
const PREVIEW_EMAIL_ACTION = "PREVIEW_ACTIVITY_EMAIL_ACTION";
const SEND_EMAIL_ACTION = "SEND_ACTIVITY_EMAIL_ACTION";

// Popup-opening result kinds (whitelist — capture-form-action,
// odoo-external-capture-review): chat opens the proposal session, form the
// capture form, review the capture review; all use the same popup pattern.
const POPUP_WINDOWS = {
    chat: "evie_proposal_chat",
    form: "evie_capture_form",
    review: "evie_capture_review",
};

// The action last started per capsule, as in the Evie admin client: actions
// share their busy field (e.g. action_status GENERATING), so while the
// capsule is busy only this one shows as running; the others holding the
// same busy status are disabled without a spinner. Module-level, so it
// survives remounts.
const startedActionByCapsule = reactive({});

export class EvieSpecialistDialog extends Component {
    static template = "evie_base.EvieSpecialistDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        title: String,
        specialists: Array,
        onConfirm: Function,
    };

    setup() {
        this.state = useState({
            specialistId: this.props.specialists[0]?.id,
        });
    }

    onSpecialistChange(ev) {
        // parseInt lives in component code: bare identifiers in OWL
        // template expressions resolve against the component context, so
        // global functions are undefined there (compiled to
        // ctx['parseInt'] — the "v2 is not a function" crash).
        this.state.specialistId = parseInt(ev.target.value, 10);
    }

    onConfirm() {
        this.props.onConfirm(this.state.specialistId);
        this.props.close();
    }
}

export class EvieCapsuleActions extends Component {
    static template = "evie_base.EvieCapsuleActions";
    static props = {
        capsuleType: String,
        capsuleId: { type: [Number, String, Boolean], optional: true },
        remoteId: { type: [Number, Boolean], optional: true },
        status: { type: [String, Boolean], optional: true },
        resModel: { type: String, optional: true },
        resId: { type: [Number, Boolean], optional: true },
        capsuleIdField: { type: String, optional: true },
        onSettled: { type: Function, optional: true },
        /** Host form record (evie_actions field): save-before-preview without closing. */
        record: { type: Object, optional: true },
        /** @deprecated Kept for call-site compatibility; layout is always the Actions menu. */
        stacked: { type: Boolean, optional: true },
    };
    static defaultProps = {
        stacked: false,
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.dialogService = useService("dialog");
        this.actionProgress = useService("evie_action_progress");
        this.menuRoot = useRef("menuRoot");
        this.state = useState({
            ok: true,
            loaded: false,
            actions: [],
            capsuleId: false,
            pending: {}, // action_type -> true while its request is in flight
            menuOpen: false,
            /** Optimistic in-flight label until Evie reports running / settles. */
            inFlightLabel: "",
            inFlightType: "",
        });
        this.started = useState(startedActionByCapsule);
        this.loading = false;

        onWillStart(() => this.load(this.props));
        onWillUpdateProps((next) => {
            if (next.capsuleType !== this.props.capsuleType
                    || next.resModel !== this.props.resModel
                    || next.resId !== this.props.resId) {
                return this.load(next);
            }
        });
        onMounted(() => {
            this.pollTimer = setInterval(() => {
                if (this.live && this.busy && !document.hidden) {
                    this.load(this.props);
                }
            }, POLL_INTERVAL_MS);
        });
        this.evieRefresh = useService("evie_refresh");
        this._evieRefreshUnsubscribe = this.evieRefresh.subscribe((payload) => {
            if (
                !this.live
                || !this.evieRefresh.matches(payload, {
                    resModel: this.props.resModel,
                    resId: this.props.resId,
                    scopes: ["actions", "record", "documents"],
                })
            ) {
                return;
            }
            this.state.inFlightLabel = "";
            this.state.inFlightType = "";
            void this.load(this.props);
        });
        onWillUnmount(() => {
            clearInterval(this.pollTimer);
            this._evieRefreshUnsubscribe?.();
        });
        useExternalListener(window, "focus", () => {
            if (this.live) {
                this.load(this.props);
            }
        });
        useExternalListener(window, "pointerdown", (event) => {
            if (!this.state.menuOpen) {
                return;
            }
            const root = this.menuRoot.el;
            if (root && !root.contains(event.target)) {
                this.state.menuOpen = false;
            }
        });
    }

    get menuLabel() {
        return _t("Actions");
    }

    get anyRunning() {
        if (this.state.inFlightType || Object.values(this.state.pending).some(Boolean)) {
            return true;
        }
        if (this.live) {
            void this.actionProgress.state.entries;
            if (this.actionProgress.get(this.props.resModel, this.props.resId)) {
                return true;
            }
        }
        return this.state.actions.some((action) => this.isActionRunning(action));
    }

    /** Label for the in-flight action (button title); placeholder lives on Documents. */
    get waitingText() {
        if (this.state.inFlightLabel) {
            return sprintf(
                _t("%s is running — results appear below when ready."),
                this.state.inFlightLabel,
            );
        }
        const progress = this.live
            ? this.actionProgress.get(this.props.resModel, this.props.resId)
            : null;
        if (progress?.label) {
            return sprintf(
                _t("%s is running — results appear below when ready."),
                progress.label,
            );
        }
        const running = this.state.actions.find((action) => this.isActionRunning(action));
        if (!running) {
            return "";
        }
        const label = String(running.text || "").trim() || _t("Action");
        return sprintf(
            _t("%s is running — results appear below when ready."),
            label,
        );
    }

    _markInFlight(action) {
        const label = String(action?.text || "").trim() || _t("Action");
        const actionType = String(action?.action_type || "").trim();
        this.state.inFlightLabel = label;
        this.state.inFlightType = actionType;
        if (this.live) {
            this.actionProgress.set(this.props.resModel, this.props.resId, {
                label,
                actionType,
            });
        }
    }

    _clearInFlight() {
        this.state.inFlightLabel = "";
        this.state.inFlightType = "";
        if (this.live) {
            this.actionProgress.clear(this.props.resModel, this.props.resId);
        }
    }

    toggleMenu() {
        this.state.menuOpen = !this.state.menuOpen;
    }

    closeMenu() {
        this.state.menuOpen = false;
    }

    onPanelKeydown(ev) {
        if (ev.key === "Escape") {
            this.closeMenu();
        }
    }

    get live() {
        return Boolean(this.props.resModel && this.props.resId);
    }

    get capsuleId() {
        return this.live ? this.state.capsuleId : this.props.capsuleId;
    }

    get remoteId() {
        return this.props.remoteId || (this.live ? this.props.resId : false);
    }

    get capsuleKey() {
        return this.capsuleId ? String(this.capsuleId) : "";
    }

    /** Whether the capsule is busy, i.e. any action holds its busy status. */
    get busy() {
        return this.state.actions.some((action) => this.isActionBusy(action));
    }

    /**
     * Actions clustered by YAML ``ui_group`` for labeled sections.
     * Groups sort by ``ui_group_order`` then key; actions within a group
     * by ``order`` then text. Actions without a group form one unlabeled
     * bucket (kept last) so older payloads still render flat.
     */
    /**
     * Display label for a group key — prefer YAML ``ui_group_label``, else
     * title-case the key so CRM forms always show section chrome.
     */
    _groupLabel(key, explicit) {
        if (explicit) {
            return explicit;
        }
        if (!key) {
            return "Actions";
        }
        return String(key)
            .split(/[_-]+/)
            .filter(Boolean)
            .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
            .join(" ");
    }

    get actionGroups() {
        const buckets = new Map();
        for (const action of this.state.actions) {
            const key = action.ui_group || "";
            if (!buckets.has(key)) {
                buckets.set(key, {
                    key: key || "_ungrouped",
                    label: this._groupLabel(key, action.ui_group_label || ""),
                    order: Number.isFinite(action.ui_group_order)
                        ? action.ui_group_order
                        : (key ? 1000 : Number.POSITIVE_INFINITY),
                    actions: [],
                });
            } else if (action.ui_group_label) {
                // Prefer an explicit label once one arrives in the bucket.
                buckets.get(key).label = action.ui_group_label;
            }
            buckets.get(key).actions.push(action);
        }
        const groups = [...buckets.values()];
        for (const group of groups) {
            group.actions.sort((a, b) => {
                const ao = Number.isFinite(a.order) ? a.order : 1000;
                const bo = Number.isFinite(b.order) ? b.order : 1000;
                if (ao !== bo) {
                    return ao - bo;
                }
                return String(a.text || "").localeCompare(String(b.text || ""));
            });
        }
        groups.sort((a, b) => {
            if (a.order !== b.order) {
                return a.order - b.order;
            }
            return String(a.key).localeCompare(String(b.key));
        });
        return groups;
    }

    /** The started action while the capsule is busy, when known. */
    get runningAction() {
        const started = this.started[this.capsuleKey];
        return this.state.actions.find(
            (action) => action.action_type === started && this.isActionBusy(action)) || null;
    }

    async load(props) {
        if (this.loading) {
            return;
        }
        this.loading = true;
        const wasBusy = this.state.loaded && this.busy;
        try {
            const live = Boolean(props.resModel && props.resId);
            const result = live
                ? await this.orm.silent.call("evie.actions", "get_record_actions", [
                    props.capsuleType, props.resModel, props.resId,
                    props.capsuleIdField || "x_evie_capsule_id",
                ])
                : await this.orm.call("evie.actions", "get_actions", [props.capsuleType]);
            this.state.ok = result.ok;
            this.state.actions = result.actions || [];
            this.state.capsuleId = result.capsule_id || false;
        } catch {
            this.state.ok = false;
        } finally {
            this.state.loaded = true;
            this.loading = false;
        }
        if (wasBusy && !this.busy) {
            // Keep the Documents placeholder until evie_refresh clears it.
            this.state.inFlightLabel = "";
            this.state.inFlightType = "";
            this.props.onSettled?.();
        } else if (this.state.inFlightType && this.busy) {
            // Server caught up — keep progress entry, drop local-only label dup.
            this.state.inFlightLabel = this.state.inFlightLabel || this.waitingText;
        }
    }

    /**
     * Whether Evie would refuse the action now (capsule holds one of its
     * busy statuses). Disabled without a spinner unless it is also running.
     */
    isActionBusy(action) {
        if (this.live) {
            // New discovery: explicit blocked flag. Older payloads used
            // running for "would refuse" — keep that as the disable check.
            if (typeof action?.blocked === "boolean") {
                return action.blocked;
            }
            return Boolean(action?.running);
        }
        // Busy-state metadata from the discovery payload
        // (sync-activity-proposal-to-odoo): the action's declared
        // busy_statuses matched against the given status. An explicitly
        // EMPTY list means the action has no busy concept — the status
        // holds the LAST run's terminal state (e.g. DONE), which must never
        // mark this action as running.
        if (action && Array.isArray(action.busy_statuses)) {
            return action.busy_statuses.length > 0
                && action.busy_statuses.includes(this.props.status);
        }
        // Fallback for discovery payloads predating busy metadata (old
        // Evie version or cache during rollout): any non-empty status
        // means an action is in flight.
        return Boolean(this.props.status);
    }

    /**
     * The action actually in progress: spinner + In progress pill.
     * Prefers the server's ``running`` flag (survives refresh); falls back
     * to the action started in this browser while the capsule is busy.
     */
    isActionRunning(action) {
        if (this.state.pending[action.action_type]) {
            return true;
        }
        // Keep the spinner from the moment Evie accepts the action, even
        // before discovery reports ``running``.
        if (this.state.inFlightType && action.action_type === this.state.inFlightType) {
            return true;
        }
        if (this.live && typeof action?.blocked === "boolean") {
            return Boolean(action.running);
        }
        return this.runningAction?.action_type === action.action_type;
    }

    isDisabled(action) {
        return !action.available || this.isActionRunning(action) || this.isActionBusy(action);
    }

    actionIcon(action) {
        if (this.isInteractive(action)) {
            return "fa-comments-o";
        }
        if (action.class === "btn-success") {
            return "fa-check";
        }
        return action.action_kind === "START_SPECIALIST" ? "fa-play" : "fa-bolt";
    }

    isDangerAction(action) {
        const cls = String(action?.class || "").toLowerCase();
        if (cls.includes("danger")) {
            return true;
        }
        const hay = `${String(action?.action_type || "").toLowerCase()} ${String(action?.text || "").toLowerCase()}`;
        return /\bdiscard\b/.test(hay) || hay.includes("discard");
    }

    isInteractive(action) {
        // Interactive actions (interactive-activity-proposal-entry-points)
        // open an Evie popup instead of enqueueing a background run.
        return String(action?.execution || "").toLowerCase() === "interactive";
    }

    async onAction(action) {
        if (this.isDisabled(action)) {
            return;
        }
        this.closeMenu();
        if ([PREVIEW_EMAIL_ACTION, SEND_EMAIL_ACTION].includes(action.action_type)) {
            // Activity dialog Save closes the popup; save the dirty form here
            // instead, then pass editorial so Evie can compose before inbound
            // upsert catches up.
            if (!(await this._saveHostRecordIfNeeded())) {
                return;
            }
            const editorial = this._editorialDraft();
            this.dialogService.add(EvieEmailDeliveryDialog, {
                onPreview: (args) => this._executeEmailAction(
                    PREVIEW_EMAIL_ACTION, { ...args, editorial }),
                onSend: (args) => this._executeEmailAction(
                    SEND_EMAIL_ACTION, { ...args, editorial }),
                onSettled: this.props.onSettled,
            });
            return;
        }
        // Selector-first specialist flow (odoo-selector-first-specialist-
        // flow): never offer a pre-emptive choice. The platform resolves
        // the specialist through the shared ladder (explicit id -> single
        // active -> selector rules); only when it answers choice_required
        // does the picker open as the fallback (see _execute).
        await this._execute(action, null);
    }

    async _saveHostRecordIfNeeded() {
        const record = this.props.record;
        if (!record || typeof record.save !== "function") {
            return true;
        }
        try {
            const dirty = typeof record.isDirty === "function"
                ? await record.isDirty()
                : Boolean(record.dirty);
            if (!dirty) {
                return true;
            }
            const saved = await record.save({ reload: true });
            return saved !== false;
        } catch {
            this.notification.add(
                _t("Could not save the activity before opening Email preview."),
                { type: "danger" },
            );
            return false;
        }
    }

    _editorialDraft() {
        const data = this.props.record?.data;
        if (!data) {
            return {};
        }
        const draft = {};
        if ("x_evie_final_subject" in data) {
            draft.final_subject = data.x_evie_final_subject || "";
        }
        if ("x_evie_final_content" in data) {
            draft.final_content = data.x_evie_final_content || "";
        }
        return draft;
    }

    async _executeEmailAction(actionType, args) {
        // The generic integration endpoint asserts the current Odoo identity
        // and returns the same preview/send DTO as the Evie admin channel.
        return this.orm.call(
            "evie.actions", "execute_action", [actionType],
            {
                capsule_id: this.capsuleId || null,
                remote_id: this.remoteId || null,
                arguments: args,
            });
    }

    async _execute(action, specialistId) {
        this.state.pending[action.action_type] = true;
        try {
            const data = await this.orm.call(
                "evie.actions", "execute_action",
                [action.action_type],
                {
                    capsule_id: this.capsuleId || null,
                    remote_id: this.remoteId || null,
                    specialist_id: specialistId,
                });
            if (data && data.choice_required) {
                // Pool > 1 and no selector rule matched this capsule: the
                // picker is the fallback, mirroring the Evie UI's
                // specialist_choice_required flow. Nothing was started.
                this.dialogService.add(EvieSpecialistDialog, {
                    title: action.text,
                    specialists: data.specialists || [],
                    onConfirm: (chosenId) => this._execute(action, chosenId),
                });
                return;
            }
            if (data && POPUP_WINDOWS[data.kind] && data.url) {
                window.open(data.url, POPUP_WINDOWS[data.kind], "width=520,height=720,popup=yes");
                return;
            }
            if (this.capsuleKey) {
                this.started[this.capsuleKey] = action.action_type;
            }
            // Mark in-flight immediately so the Documents placeholder shows
            // before Evie discovery reports ``running``.
            this._markInFlight(action);
            this.notification.add(
                data?.message || _t("The action was accepted by Evie."),
                { type: "success" });
            if (this.live) {
                await this.load(this.props);
            }
            // Background jobs stay busy — refresh the host when polling
            // clears that state. Instant / sync actions settle now.
            if (!this.busy) {
                this.props.onSettled?.();
                // Instant actions: drop local label; host refresh / bus clears progress.
                this.state.inFlightLabel = "";
                this.state.inFlightType = "";
            }
        } catch (error) {
            this._clearInFlight();
            this.notification.add(
                error.data?.message || _t("Could not execute the Evie action."),
                { type: "danger" });
        } finally {
            delete this.state.pending[action.action_type];
        }
    }
}
