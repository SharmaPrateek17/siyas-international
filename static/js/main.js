/* Siya's International — Main JS */

document.addEventListener('DOMContentLoaded', function () {

    // === Mobile Sidebar Toggle ===
    const sidebar = document.querySelector('.si-sidebar');
    const overlay = document.querySelector('.si-sidebar-overlay');
    const toggleBtn = document.querySelector('.si-mobile-toggle');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('open');
            if (overlay) overlay.classList.toggle('active');
        });
    }

    if (overlay) {
        overlay.addEventListener('click', function () {
            sidebar.classList.remove('open');
            overlay.classList.remove('active');
        });
    }

    // === Auto-dismiss alerts after 5 seconds ===
    document.querySelectorAll('.si-alert[data-auto-dismiss]').forEach(function (alert) {
        setTimeout(function () {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-8px)';
            setTimeout(function () { alert.remove(); }, 300);
        }, 5000);
    });

    // === Dismiss alert on click ===
    document.querySelectorAll('.si-alert .close-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const alert = btn.closest('.si-alert');
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-8px)';
            setTimeout(function () { alert.remove(); }, 300);
        });
    });
});
