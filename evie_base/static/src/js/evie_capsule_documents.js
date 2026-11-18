/** @odoo-module */

/**
 * Reusable Evie capsule documents component.
 *
 * Lists the documents linked to a record's capsule in Evie (the
 * CRM_ENTITY_HAS_DOCUMENT relation) and opens one in the Evie document
 * view on click. Users with write access on the record can link an
 * existing Evie document (Evie picker breakout) and unlink documents.
 * Refreshes when the window regains focus (e.g. after an Evie popup
 * produced a document or the picker linked one) and whenever
 * ``refreshKey`` changes, so a host can trigger a reload after an action
 * settled.
 *
 * Usage in a component:
 *     <EvieCapsuleDocuments resModel="'mail.activity'" resId="activityId"
 *                           refreshKey="state.documentsKey"/>
 *
 * Usage in a form view (view widget):
 *     <widget name="evie_capsule_documents"/>
 */

import { Component, onWillStart, onWillUnmount, onWillUpdateProps, useExternalListener, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatDateTime } from "@web/core/l10n/dates";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { sprintf } from "@web/core/utils/strings";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

const { DateTime } = luxon;

// Transient "Copied" feedback on the copy tracked link button
// (copy-tracked-document-link).
const COPIED_FEEDBACK_MS = 2000;

const FILE_ICONS = {
    pdf: "fa-file-pdf-o",
    doc: "fa-file-word-o",
    docx: "fa-file-word-o",
    xls: "fa-file-excel-o",
    xlsx: "fa-file-excel-o",
    csv: "fa-file-excel-o",
    ppt: "fa-file-powerpoint-o",
    pptx: "fa-file-powerpoint-o",
    md: "fa-file-text-o",
    txt: "fa-file-text-o",
    html: "fa-file-code-o",
    png: "fa-file-image-o",
    jpg: "fa-file-image-o",
    jpeg: "fa-file-image-o",
    mp3: "fa-file-audio-o",
    wav: "fa-file-audio-o",
    m4a: "fa-file-audio-o",
    mp4: "fa-file-video-o",
};

export class EvieCapsuleDocuments extends Component {
    static template = "evie_base.EvieCapsuleDocuments";
    static props = {
        resModel: String,
        resId: { type: [Number, Boolean], optional: true },
        capsuleIdField: { type: String, optional: true },
        refreshKey: { optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.dialog = useService("dialog");
        this.actionProgress = useService("evie_action_progress");
        this.state = useState({
            loaded: false,
            ok: true,
            linked: true,
            canWrite: false,
            documents: [],
            opening: null,
            openingPicker: false,
            savingShare: null,
            unlinking: null,
            copying: null,
            copied: null,
        });
        this.loading = false;
        this._copiedTimer = null;

        onWillStart(() => this.load(this.props));
        onWillUpdateProps((next) => {
            if (next.refreshKey !== this.props.refreshKey
                    || next.resModel !== this.props.resModel
                    || next.resId !== this.props.resId) {
                return this.load(next);
            }
        });
        useExternalListener(window, "focus", () => this.load(this.props));
        this.evieRefresh = useService("evie_refresh");
        this._evieRefreshUnsubscribe = this.evieRefresh.subscribe((payload) => {
            if (
                !this.evieRefresh.matches(payload, {
                    resModel: this.props.resModel,
                    resId: this.props.resId,
                    scopes: ["documents", "record"],
                })
            ) {
                return;
            }
            void this.load(this.props);
        });
        onWillUnmount(() => {
            this._evieRefreshUnsubscribe?.();
            if (this._copiedTimer) {
                browser.clearTimeout(this._copiedTimer);
            }
        });
    }

    async load(props) {
        if (this.loading || !props.resId) {
            return;
        }
        this.loading = true;
        try {
            const result = await this.orm.silent.call(
                "evie.capsule.documents", "get_documents",
                [props.resModel, props.resId, props.capsuleIdField || "x_evie_capsule_id"]);
            this.state.ok = result.ok;
            this.state.linked = result.linked;
            this.state.canWrite = Boolean(result.can_write);
            this.state.documents = result.documents || [];
        } catch {
            this.state.ok = false;
        } finally {
            this.state.loaded = true;
            this.loading = false;
        }
    }

    /** In-flight Evie action whose result will land in this list. */
    get actionWaiting() {
        // Touch reactive map so the placeholder appears/disappears live.
        void this.actionProgress.state.entries;
        return this.actionProgress.get(this.props.resModel, this.props.resId);
    }

    get actionWaitingText() {
        const waiting = this.actionWaiting;
        if (!waiting) {
            return "";
        }
        const label = waiting.label || _t("Action");
        return sprintf(
            _t("%s is running — new documents appear here when ready."),
            label,
        );
    }

    fileIcon(document) {
        return FILE_ICONS[String(document.file_type || "").toLowerCase()] || "fa-file-o";
    }

    formatDate(document) {
        if (!document.created_at) {
            return "";
        }
        const value = DateTime.fromISO(document.created_at, { zone: "utc" });
        return value.isValid ? formatDateTime(value) : "";
    }

    get showShare() {
        // The shared-in-outreach flag only makes sense on activities
        // (tracked-document-links): outreach is composed per activity.
        return this.props.resModel === "mail.activity";
    }

    // The copy tracked link button lives in the same activity-only
    // context as the share flag; the document must also be shareable
    // (copy-tracked-document-link).
    showCopy(document) {
        return this.showShare && Boolean(document.shareable);
    }

    viewCountLabel(document) {
        const count = document.tracked_link?.view_count || 0;
        return count === 1 ? _t("1 view") : _t("%s views", count);
    }

    lastViewedTitle(document) {
        const at = document.tracked_link?.last_viewed_at;
        if (!at) {
            return _t("Not viewed yet");
        }
        const value = DateTime.fromISO(at, { zone: "utc" });
        return value.isValid ? _t("Last viewed: %s", formatDateTime(value)) : "";
    }

    get showActions() {
        return this.state.ok && this.state.linked && this.state.canWrite;
    }

    async openPicker() {
        if (this.state.openingPicker) {
            return;
        }
        this.state.openingPicker = true;
        try {
            const action = await this.orm.call(
                "evie.capsule.documents", "open_picker",
                [this.props.resModel, this.props.resId,
                    this.props.capsuleIdField || "x_evie_capsule_id"]);
            // Evie outbreak window (same pattern as interactive capsule
            // actions): the Document Picker runs in Evie; Odoo refreshes
            // the list when this window regains focus.
            if (action?.type === "ir.actions.act_url" && action.url) {
                window.open(
                    action.url,
                    "evie_document_picker",
                    "width=960,height=720,popup=yes");
            } else {
                await this.action.doAction(action);
            }
        } catch (error) {
            this.notification.add(
                error.data?.message || _t("Could not open the document picker."),
                { type: "danger" });
        } finally {
            this.state.openingPicker = false;
        }
    }

    unlinkDocument(document) {
        if (this.state.unlinking) {
            return;
        }
        this.dialog.add(ConfirmationDialog, {
            title: _t("Unlink document"),
            body: _t(
                "Unlink \"%s\" from this record? The document itself stays in Evie — only the link is removed.",
                document.name),
            confirmLabel: _t("Unlink from record"),
            confirm: async () => {
                this.state.unlinking = document.relation_id;
                try {
                    await this.orm.call(
                        "evie.capsule.documents", "unlink_document",
                        [this.props.resModel, this.props.resId, document.relation_id,
                            this.props.capsuleIdField || "x_evie_capsule_id"]);
                    this.state.documents = this.state.documents.filter(
                        (entry) => entry.relation_id !== document.relation_id);
                    this.notification.add(
                        _t("Unlinked \"%s\" from this record.", document.name),
                        { type: "success" });
                } catch (error) {
                    this.notification.add(
                        error.data?.message || _t("Could not unlink the document."),
                        { type: "danger" });
                } finally {
                    this.state.unlinking = null;
                }
            },
            cancel: () => {},
        });
    }

    async copyTrackedLink(document) {
        // Copy the document's tracked short link, minting it on first use
        // (copy-tracked-document-link). The counters appear in the row as
        // soon as the alias exists.
        if (this.state.copying) {
            return;
        }
        this.state.copying = document.relation_id;
        try {
            if (!document.tracked_link?.short_url) {
                const result = await this.orm.call(
                    "evie.capsule.documents", "copy_tracked_link",
                    [this.props.resModel, this.props.resId, document.relation_id,
                        this.props.capsuleIdField || "x_evie_capsule_id"]);
                document.tracked_link = {
                    short_url: result.short_url,
                    view_count: result.view_count || 0,
                    last_viewed_at: result.last_viewed_at || null,
                };
            }
            await this.writeClipboardText(document.tracked_link.short_url);
            this.state.copied = document.relation_id;
            if (this._copiedTimer) {
                browser.clearTimeout(this._copiedTimer);
            }
            this._copiedTimer = browser.setTimeout(() => {
                this.state.copied = null;
                this._copiedTimer = null;
            }, COPIED_FEEDBACK_MS);
        } catch (error) {
            browser.console.error("Evie copy tracked link failed:", error);
            this.notification.add(
                error.data?.message || _t("Could not copy the tracked link."),
                { type: "danger" });
        } finally {
            this.state.copying = null;
        }
    }

    async writeClipboardText(text) {
        // The Clipboard API only exists in secure contexts (HTTPS or
        // localhost); over plain HTTP fall back to the hidden-textarea
        // trick. Note: the method argument is named `document`, so the DOM
        // document is reached through `window.document` here.
        if (window.isSecureContext && window.navigator.clipboard) {
            await window.navigator.clipboard.writeText(text);
            return;
        }
        const textarea = window.document.createElement("textarea");
        textarea.value = text;
        textarea.style.position = "fixed";
        textarea.style.opacity = "0";
        window.document.body.appendChild(textarea);
        textarea.select();
        try {
            if (!window.document.execCommand("copy")) {
                throw new Error("execCommand('copy') was rejected");
            }
        } finally {
            textarea.remove();
        }
    }

    async toggleShared(document) {
        if (this.state.savingShare) {
            return;
        }
        const wanted = !document.shared_in_outreach;
        this.state.savingShare = document.relation_id;
        try {
            const applied = await this.orm.call(
                "evie.capsule.documents", "set_shared_in_outreach",
                [this.props.resModel, this.props.resId, document.relation_id,
                    wanted, this.props.capsuleIdField || "x_evie_capsule_id"]);
            document.shared_in_outreach = applied;
        } catch (error) {
            this.notification.add(
                error.data?.message || _t("Could not update the document."),
                { type: "danger" });
        } finally {
            this.state.savingShare = null;
        }
    }

    async openDocument(document) {
        if (this.state.opening) {
            return;
        }
        this.state.opening = document.document_version_id;
        try {
            const action = await this.orm.call(
                "evie.capsule.documents", "open_document",
                [this.props.resModel, this.props.resId, document.document_version_id,
                    this.props.capsuleIdField || "x_evie_capsule_id"]);
            await this.action.doAction(action);
        } catch (error) {
            this.notification.add(
                error.data?.message || _t("Could not open the document."),
                { type: "danger" });
        } finally {
            this.state.opening = null;
        }
    }
}

export class EvieCapsuleDocumentsWidget extends Component {
    static template = "evie_base.EvieCapsuleDocumentsWidget";
    static components = { EvieCapsuleDocuments };
    static props = {
        record: Object,
        capsuleIdField: { type: String, optional: true },
        readonly: { type: Boolean, optional: true },
    };

    /** Bump when the capsule or action status changes so lists refresh after Evie actions. */
    get refreshKey() {
        const data = this.props.record?.data || {};
        const capsuleField = this.props.capsuleIdField || "x_evie_capsule_id";
        return `${data[capsuleField] || ""}:${data.x_evie_action_status || ""}`;
    }
}

export const evieCapsuleDocumentsWidget = {
    component: EvieCapsuleDocumentsWidget,
    extractProps: ({ attrs }) => ({
        capsuleIdField: attrs.capsule_id_field,
    }),
};

registry.category("view_widgets").add("evie_capsule_documents", evieCapsuleDocumentsWidget);
