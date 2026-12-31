
let currentIdx = 0;
let images = [];

// Se GASTBOK_INSTALLATION.md. Använd endast projektets publika nyckel, aldrig en secret/service_role-nyckel.
const SUPABASE_URL = 'https://skeiekepjxhmvrddgfoc.supabase.co';
const SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_QnwC7J5crsWPJRznTMNqVw_glXoyaFb';
const GUESTBOOK_PAGE_SIZE = 6;

function serviceConfigured() {
    return Boolean(SUPABASE_URL && SUPABASE_PUBLISHABLE_KEY);
}

async function serviceCall(functionName, body) {
    const response = await fetch(`${SUPABASE_URL.replace(/\/$/, '')}/rest/v1/rpc/${functionName}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'apikey': SUPABASE_PUBLISHABLE_KEY,
        },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error(`Tjänsten svarade med ${response.status}`);
    return response.json();
}

async function initVisitorCount() {
    const counter = document.getElementById('visitor-count');
    if (!counter || !serviceConfigured()) return;
    try {
        let visitor = localStorage.getItem('art-vault-visitor');
        if (!visitor) {
            visitor = crypto.randomUUID();
            localStorage.setItem('art-vault-visitor', visitor);
        }
        const count = await serviceCall('art_vault_visit', { visitor_id: visitor });
        if (!Number.isSafeInteger(count) || count < 0) throw new Error('Ogiltigt antal besökare');
        counter.textContent = `Unika besökare: ${count.toLocaleString('sv-SE')}`;
    } catch (error) {
        console.error('Besöksräknaren kunde inte laddas:', error);
        counter.textContent = 'Besöksräknaren är inte tillgänglig.';
    }
}

function initGuestbook() {
    const form = document.getElementById('guestbook-form');
    if (!form) return;
    const entries = document.getElementById('guestbook-entries');
    const status = document.getElementById('guestbook-status');
    const formStatus = document.getElementById('guestbook-form-status');
    const previous = document.getElementById('guestbook-prev');
    const next = document.getElementById('guestbook-next');
    const pageNumber = document.getElementById('guestbook-page-number');
    const submit = form.querySelector('button[type="submit"]');
    let page = 0;
    let hasMore = false;
    let loading = false;
    let sending = false;

    if (!serviceConfigured()) {
        status.textContent = 'Gästboken är inte aktiverad ännu.';
        formStatus.textContent = 'Det går inte att skicka hälsningar innan tjänsten har konfigurerats.';
        submit.disabled = true;
        return;
    }

    async function loadPage(target) {
        if (loading) return;
        loading = true;
        previous.disabled = true;
        next.disabled = true;
        submit.disabled = true;
        status.textContent = 'Laddar hälsningar…';
        try {
            const result = await serviceCall('art_vault_messages', { page_number: target });
            if (!Array.isArray(result) || result.length > GUESTBOOK_PAGE_SIZE + 1 ||
                result.some(item => typeof item.name !== 'string' || typeof item.message !== 'string' ||
                    !Number.isFinite(Date.parse(item.created_at)))) {
                throw new Error('Ogiltigt svar från gästboken');
            }
            const visible = result.slice(0, GUESTBOOK_PAGE_SIZE);
            const fragment = document.createDocumentFragment();
            for (const item of visible) {
                const article = document.createElement('article');
                article.className = 'guestbook-entry';
                const heading = document.createElement('h3');
                heading.textContent = item.name;
                const date = document.createElement('time');
                date.dateTime = item.created_at;
                date.textContent = new Date(item.created_at).toLocaleDateString('sv-SE');
                const message = document.createElement('p');
                message.textContent = item.message;
                article.append(heading, date, message);
                fragment.append(article);
            }
            entries.replaceChildren(fragment);
            page = target;
            hasMore = result.length > GUESTBOOK_PAGE_SIZE;
            pageNumber.textContent = `Sida ${page + 1}`;
            status.textContent = visible.length ? '' : 'Inga hälsningar ännu. Bli den första att skriva!';
        } catch (error) {
            console.error('Gästboken kunde inte laddas:', error);
            status.textContent = 'Hälsningarna kunde inte laddas. Ladda om sidan och försök igen.';
        } finally {
            loading = false;
            previous.disabled = sending || page === 0;
            next.disabled = sending || !hasMore;
            submit.disabled = sending;
        }
    }

    previous.addEventListener('click', () => loadPage(page - 1));
    next.addEventListener('click', () => loadPage(page + 1));
    form.addEventListener('submit', async event => {
        event.preventDefault();
        const name = form.elements.namedItem('name').value.trim();
        const message = form.elements.namedItem('message').value.trim();
        if (!name || !message) {
            formStatus.textContent = 'Ange både namn och hälsning.';
            return;
        }
        submit.disabled = true;
        sending = true;
        previous.disabled = true;
        next.disabled = true;
        formStatus.textContent = 'Skickar hälsningen…';
        try {
            await serviceCall('art_vault_add_message', { author_name: name, greeting: message });
            form.reset();
            formStatus.textContent = 'Tack för din hälsning!';
            await loadPage(0);
        } catch (error) {
            console.error('Hälsningen kunde inte skickas:', error);
            formStatus.textContent = 'Hälsningen kunde inte skickas. Försök igen.';
        } finally {
            sending = false;
            submit.disabled = false;
            previous.disabled = page === 0;
            next.disabled = !hasMore;
        }
    });
    loadPage(0);
}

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
    initVisitorCount();
    initGuestbook();
});

// Även sidor som återställs med bakåtknappen ska vara mörka.
window.addEventListener('pageshow', () => applyTheme('dark'));
