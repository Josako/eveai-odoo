/** @odoo-module */

/**
 * Evie Pipeline kanban (sales-accepted-phase-funnel-mapping).
 *
 * A js_class-scoped extension of the native kanban for the Evie Pipeline
 * board only: every lane header keeps the Evie phase as its title and shows
 * the mapped Odoo stage name(s) as a small muted subtitle beneath it
 * (default stage first). Lead phases and stages without a mapping render
 * without a subtitle.
 *
 * The subtitle map is fetched once per board mount by the renderer into a
 * shared reactive store; headers read it synchronously. Doing this in a
 * per-header onWillStart deadlocks the kanban's own render/update cycle
 * (silent blank board — verified on Odoo 19), so the async work lives one
 * level up.
 *
 * Sort-by menu (19.0.1.43.0 / 19.0.1.44.0): modes come from
 * ``crm.lead.evie_pipeline_sort_modes()`` (declarative Python specs filtered
 * by which fields exist — same discovery idea as Evie admin filter_fields),
 * then apply through the search model's globalOrderBy.
 *
 * Odoo 19 note: the kanban column header lives in `KanbanHeader`
 * (`web.KanbanHeader` template); there is no separate KanbanColumn component
 * any more.
 */

import { Component, onWillStart, reactive, useState } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { KanbanHeader } from "@web/views/kanban/kanban_header";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";

// Shared reactive store, (re)filled by the renderer on each board mount.
// Read during header rendering, so subtitles appear as soon as the RPC lands.
const subtitleStore = reactive({ map: {} });

function orderByKey(orderBy = []) {
    return orderBy
        .map((term) => `${term.name}:${term.asc === false ? "desc" : "asc"}`)
        .join("|");
}

export function sortModeIdForOrderBy(orderBy = [], modes = [], fallbackId = "") {
    const key = orderByKey(orderBy);
    if (key) {
        const match = modes.find((mode) => orderByKey(mode.orderBy) === key);
        if (match) {
            return match.id;
        }
    }
    if (fallbackId && modes.some((mode) => mode.id === fallbackId)) {
        return fallbackId;
    }
    return modes[0]?.id || "";
}

export class EviePipelineSortMenu extends Component {
    static template = "evie_crm.EviePipelineSortMenu";
    static components = { Dropdown, DropdownItem };
    static props = {
        modeId: String,
        modes: { type: Array },
        onSelect: Function,
    };

    get current() {
        return (
            this.props.modes.find((mode) => mode.id === this.props.modeId) ||
            this.props.modes[0] ||
            { id: "", label: "Sort", icon: "fa-sort" }
        );
    }

    select(modeId) {
        this.props.onSelect(modeId);
    }
}

export class EviePipelineKanbanHeader extends KanbanHeader {
    static template = "evie_crm.EviePipelineKanbanHeader";

    get stageSubtitle() {
        const value = this.props.group && this.props.group.value;
        const names = (value && subtitleStore.map[value]) || [];
        return names.join(" · ");
    }
}

export class EviePipelineKanbanRenderer extends KanbanRenderer {
    static components = {
        ...KanbanRenderer.components,
        KanbanHeader: EviePipelineKanbanHeader,
    };

    setup() {
        super.setup();
        this.orm = useService("orm");
        onWillStart(async () => {
            subtitleStore.map = await this.orm.call(
                "evie.phase_stage_map", "stage_subtitles", []);
        });
    }
}

export class EviePipelineKanbanController extends KanbanController {
    static components = {
        ...KanbanController.components,
        EviePipelineSortMenu,
    };

    setup() {
        super.setup();
        this.orm = useService("orm");
        this.sortState = useState({
            modeId: "",
            modes: [],
            defaultId: "",
        });
        onWillStart(async () => {
            const payload = await this.orm.call(
                "crm.lead", "evie_pipeline_sort_modes", []);
            const modes = payload?.modes || [];
            const defaultId = payload?.default_id || modes[0]?.id || "";
            this.sortState.modes = modes;
            this.sortState.defaultId = defaultId;
            this.sortState.modeId = sortModeIdForOrderBy(
                this.env.searchModel?.orderBy || [],
                modes,
                defaultId,
            );
        });
    }

    get showSortMenu() {
        return this.sortState.modes.length > 0;
    }

    onSortModeSelect(modeId) {
        const mode =
            this.sortState.modes.find((entry) => entry.id === modeId) ||
            this.sortState.modes[0];
        if (!mode) {
            return;
        }
        this.sortState.modeId = mode.id;
        const searchModel = this.env.searchModel;
        if (!searchModel) {
            return;
        }
        searchModel.globalOrderBy = (mode.orderBy || []).map((term) => ({ ...term }));
        searchModel._notify();
    }
}

export const eviePipelineKanbanView = {
    ...kanbanView,
    Controller: EviePipelineKanbanController,
    Renderer: EviePipelineKanbanRenderer,
    buttonTemplate: "evie_crm.EviePipelineKanbanButtons",
};

registry.category("views").add("evie_pipeline_kanban", eviePipelineKanbanView);
