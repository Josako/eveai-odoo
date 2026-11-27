/** @odoo-module **/

/**
 * Shared engagement-count helpers for Evie outreach widgets
 * (personal-link clicks, sent-document clicks, …).
 *
 * Tiers: grey when untouched, orange for a first look (1–2), green once
 * engaged (3+).
 */

/**
 * @param {unknown} count
 * @returns {"none"|"low"|"high"}
 */
export function engagementTier(count) {
    const n = Number(count) || 0;
    if (n >= 3) {
        return "high";
    }
    if (n >= 1) {
        return "low";
    }
    return "none";
}

/**
 * Full class list for an engagement pill.
 * @param {unknown} count
 * @returns {string}
 */
export function engagementPillClass(count) {
    return `o_evie_count_pill o_evie_count_pill--${engagementTier(count)}`;
}
