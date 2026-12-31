
let currentIdx = 0;
let images = [];

function applyTheme(theme) {
    document.body.setAttribute('data-theme', theme);
    const toggles = document.querySelectorAll('[data-theme-toggle]');
    toggles.forEach((btn) => {
        btn.setAttribute('aria-pressed', String(theme === 'dark'));
    });
}

// Ljust läge sparas medvetet inte: varje ny sidvisning börjar mörkt.
function toggleTheme() {
    const next = document.body.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    applyTheme(next);
}

function openLightbox(src, title, galleryArray) {
    images = galleryArray;
    const lb = document.getElementById('lightbox');
    const lbImg = document.getElementById('lb-img');
    const lbCap = document.getElementById('lb-caption');
    currentIdx = images.findIndex((img) => img.src === src);
    lbImg.src = src;
    lbCap.innerText = title;
    updateSize(images[currentIdx]);
    updateCounter();
    lb.style.display = 'flex';
}

function updateSize(image) {
    const size = document.getElementById('lb-size');
    if (!size) return;
    size.textContent = image?.size || '';
    size.hidden = !size.textContent;
}

function updateCounter() {
    const counter = document.getElementById('lb-counter');
    if (counter) counter.innerText = `${currentIdx + 1} / ${images.length}`;
}

function closeLightbox() {
    const node = document.getElementById('lightbox');
    if (node) node.style.display = 'none';
}

function changeImg(dir) {
    if (images.length === 0) return;
    currentIdx += dir;
    if (currentIdx < 0) currentIdx = images.length - 1;
    if (currentIdx >= images.length) currentIdx = 0;
    document.getElementById('lb-img').src = images[currentIdx].src;
    document.getElementById('lb-caption').innerText = images[currentIdx].title;
    updateSize(images[currentIdx]);
    updateCounter();
}

function initSwipe() {
    const lb = document.getElementById('lightbox');
    if (!lb) return;
    let start = null;

    lb.addEventListener('touchstart', (e) => {
        // Nypzoom och panorering i inzoomat läge ska inte byta bild.
        const zoomed = window.visualViewport && window.visualViewport.scale > 1.01;
        start = e.touches.length === 1 && !zoomed
            ? { x: e.touches[0].clientX, y: e.touches[0].clientY }
            : null;
    }, { passive: true });

    lb.addEventListener('touchend', (e) => {
        if (!start) return;
        const dx = e.changedTouches[0].clientX - start.x;
        const dy = e.changedTouches[0].clientY - start.y;
        start = null;
        if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) changeImg(dx < 0 ? 1 : -1);
    });

    lb.addEventListener('touchcancel', () => { start = null; });
}

function showActivePill() {
    const menu = document.querySelector('.desktop-sidebar .drawer-links');
    const active = menu && menu.querySelector('a.active');
    if (active) menu.scrollLeft = active.offsetLeft - (menu.clientWidth - active.offsetWidth) / 2;
}

function toggleDrawer(force) {
    const drawer = document.getElementById('drawer');
    const backdrop = document.getElementById('drawer-backdrop');
    if (!drawer || !backdrop) return;
    const openState = typeof force === 'boolean' ? force : !drawer.classList.contains('open');
    drawer.classList.toggle('open', openState);
    backdrop.classList.toggle('open', openState);
}

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeLightbox();
        toggleDrawer(false);
    }
    if (e.key === 'ArrowRight') changeImg(1);
    if (e.key === 'ArrowLeft') changeImg(-1);
});

document.addEventListener('DOMContentLoaded', () => {
    initSwipe();
    showActivePill();
});

// Även sidor som återställs med bakåtknappen ska vara mörka.
window.addEventListener('pageshow', () => applyTheme('dark'));
