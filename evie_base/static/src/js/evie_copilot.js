/** @odoo-module */

/**
 * Evie copilot (odoo-evie-copilot): one side panel per form holding
 * everything Evie knows and can do for the record — actions, personal
 * links, qualification, documents, consent, the open-in-Evie deep links
 * and the synchronisation details. It replaces the former "Evie" notebook
 * tab, so Evie sits next to the record instead of behind a tab.
 *
 * Usage in a form view (after the sheet, before the chatter):
 *
 *     <div class="o_evie_copilot" name="evie_copilot">
 *         <group string="Actions" class="o_evie_card"> … </group>
 *     </div>
 *
 * The content is ordinary form arch, compiled by the form compiler like
 * any other node, so its fields stay part of the record: they load, save
 * and react exactly as they did on the tab. Only the frame differs:
 *
 * - wide screens (XXL, where Odoo also puts the chatter aside): a docked
 *   column on the far right, after the chatter, collapsible to a slim rail;
 *   its width slides between the two, and open or collapsed is remembered
 *   per browser;
 * - narrower screens: a drawer sliding in over the right edge, opened from
 *   the Evie button pinned to that edge;
 * - dialogs: an inline "Evie" section below the sheet, nothing to toggle.
 *
 * The content stays mounted when the panel is collapsed, so widgets do not
 * reload (or lose their state) each time it opens.
 */

import { Component, useEffect, useRef, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { SIZES } from "@web/core/ui/ui_service";
import { patch } from "@web/core/utils/patch";
import { createElement, setAttributes } from "@web/core/utils/xml";
import { FormRenderer } from "@web/views/form/form_renderer";

const OPEN_STORAGE_KEY = "evie.copilot.open";

export class EvieCopilot extends Component {
    static template = "evie_base.EvieCopilot";
    static props = {
        record: { type: Object, optional: true },
        size: { type: Number, optional: true },
        inDialog: { type: Boolean, optional: true },
        slots: { type: Object, optional: true },
    };

    setup() {
        this.root = useRef("root");
        this.panel = useRef("panel");
        this.state = useState({
            // Docked column: open unless the user collapsed it before.
            docked: browser.localStorage.getItem(OPEN_STORAGE_KEY) !== "0",
            // Drawer: always starts closed, so it never covers the record
            // the user just opened.
            drawer: false,
            drawerTop: 0,
        });
        // An opened drawer takes the focus, so keyboard users land in it
        // and Escape closes it straight away.
        useEffect(
            (open) => {
                if (open) {
                    this.panel.el?.focus();
                }
            },
            () => [this.mode === "drawer" && this.state.drawer]
        );
    }

    /** "inline" in dialogs, "docked" on XXL screens, "drawer" otherwise. */
    get mode() {
        if (this.props.inDialog) {
            return "inline";
        }
        return (this.props.size ?? SIZES.XXL) >= SIZES.XXL ? "docked" : "drawer";
    }

    get isOpen() {
        if (this.mode === "inline") {
            return true;
        }
        return this.mode === "docked" ? this.state.docked : this.state.drawer;
    }

    get rootClass() {
        return {
            [`o_evie_copilot--${this.mode}`]: true,
            "is-open": this.isOpen,
            "is-collapsed": !this.isOpen,
        };
    }

    get drawerStyle() {
        return this.mode === "drawer" ? `--o-evie-copilot-top: ${this.state.drawerTop}px;` : "";
    }

    open() {
        if (this.mode === "docked") {
            this.state.docked = true;
            browser.localStorage.setItem(OPEN_STORAGE_KEY, "1");
        } else if (this.mode === "drawer") {
            // Start the drawer below the navbar and control panel, i.e. at
            // the top of the scrolling content area.
            const content = this.root.el?.closest(".o_content");
            this.state.drawerTop = Math.max(0, Math.round(content?.getBoundingClientRect().top || 0));
            this.state.drawer = true;
        }
    }

    close() {
        if (this.mode === "docked") {
            this.state.docked = false;
            browser.localStorage.setItem(OPEN_STORAGE_KEY, "0");
        } else {
            this.state.drawer = false;
        }
    }

    onKeydown(ev) {
        if (ev.key === "Escape" && this.mode === "drawer" && this.state.drawer) {
            ev.stopPropagation();
            this.close();
        }
    }
}

/**
 * Compiles `<div class="o_evie_copilot">` into the EvieCopilot component,
 * its children compiled as the component's default slot. The slot renders
 * in the form renderer's scope, so fields and buttons inside behave as
 * anywhere else in the form.
 *
 * @this {import("@web/views/form/form_compiler").FormCompiler}
 */
function compileEvieCopilot(node, params) {
    const copilot = createElement("t");
    setAttributes(copilot, {
        "t-component": "__comp__.evieComponents.EvieCopilot",
        record: "__comp__.props.record",
        size: "__comp__.uiService.size",
        inDialog: "!!__comp__.env.inDialog",
    });
    for (const child of node.childNodes) {
        const compiled = this.compileNode(child, params);
        if (compiled) {
            copilot.append(compiled);
        }
    }
    return copilot;
}

registry.category("form_compilers").add("evie_copilot_compiler", {
    selector: "div.o_evie_copilot",
    fn: compileEvieCopilot,
    // The arch's class/name attributes describe the hook, not component
    // props; copying them onto the component would fail props validation.
    doNotCopyAttributes: true,
});

patch(FormRenderer.prototype, {
    setup() {
        super.setup();
        this.evieComponents = { EvieCopilot };
    },
});
