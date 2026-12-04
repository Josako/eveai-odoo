/** @odoo-module */

/** Open CRM review links in a popup, retaining ordinary-link fallback. */
document.addEventListener('click', (event) => {
    const link = event.target.closest?.('a.o_evie_crm_fact_review_link');
    if (!link) {
        return;
    }
    event.preventDefault();
    const popup = window.open(
        link.href,
        'evie_crm_fact_review',
        'width=960,height=760,popup=yes',
    );
    if (!popup) {
        window.location.assign(link.href);
    }
});
