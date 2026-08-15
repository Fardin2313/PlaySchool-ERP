// ============================================
// PlaySchool Hub - Main JS
// ============================================

// Sidebar toggle for mobile
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('overlay');
    if (sidebar) {
        sidebar.classList.toggle('open');
        overlay.classList.toggle('open');
    }
}

// Auto-dismiss flash messages
document.addEventListener('DOMContentLoaded', function() {
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(flash => {
        setTimeout(() => {
            flash.style.opacity = '0';
            flash.style.transform = 'translateY(-8px)';
            flash.style.transition = 'all .4s ease';
            setTimeout(() => flash.remove(), 400);
        }, 4000);
    });

    // Animate progress bars
    setTimeout(() => {
        document.querySelectorAll('[style*="width:"]').forEach(el => {
            const width = el.style.width;
            el.style.width = '0%';
            requestAnimationFrame(() => {
                setTimeout(() => { el.style.width = width; }, 100);
            });
        });
    }, 300);
});
