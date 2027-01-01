const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, 'app.js'), 'utf8');

async function visit(search, storage, requests, response = 1234) {
    const counter = { textContent: '' };
    const context = vm.createContext({
        document: {
            getElementById: id => id === 'visitor-count' ? counter : null,
            addEventListener() {},
        },
        window: { location: { search } },
        localStorage: {
            getItem: key => storage.get(key) ?? null,
            setItem: (key, value) => storage.set(key, value),
            removeItem: key => storage.delete(key),
        },
        crypto: { randomUUID: () => '8d38ea11-6e25-4501-9c4a-0b795af5f305' },
        URLSearchParams,
        AbortSignal,
        console: { error() {} },
        fetch: async (url, options) => {
            requests.push({ url, body: JSON.parse(options.body) });
            if (response === null) return { ok: false, status: 404 };
            return { ok: true, json: async () => response };
        },
    });
    vm.runInContext(source, context);
    await context.initVisitorCount();
    return counter.textContent;
}

test('exclusion persists across visits and can be removed', async () => {
    const storage = new Map();
    const requests = [];
    assert.equal(await visit('?ignore=1', storage, requests), 'Unika besökare: 1 234');
    assert.equal(storage.get('ignore_visitor'), 'true');
    assert.equal(storage.has('art-vault-visitor'), false);
    assert.match(requests[0].url, /\/art_vault_visitor_count$/);
    assert.deepEqual(requests[0].body, {});

    await visit('', storage, requests);
    assert.match(requests[1].url, /\/art_vault_visitor_count$/);
    assert.equal(storage.has('art-vault-visitor'), false);

    await visit('?ignore=0', storage, requests);
    assert.equal(storage.has('ignore_visitor'), false);
    assert.match(requests[2].url, /\/art_vault_visit$/);
    assert.equal(requests[2].body.visitor_id, storage.get('art-vault-visitor'));
});

test('me parameter enables exclusion and ignore=0 takes precedence', async () => {
    const storage = new Map();
    const requests = [];
    await visit('?me=1', storage, requests);
    assert.equal(storage.get('ignore_visitor'), 'true');
    assert.match(requests[0].url, /\/art_vault_visitor_count$/);
    await visit('?ignore=0&me=1', storage, requests);
    assert.equal(storage.has('ignore_visitor'), false);
    assert.match(requests[1].url, /\/art_vault_visit$/);
});

test('normal visits reuse the same visitor identifier', async () => {
    const storage = new Map([['art-vault-visitor', 'existing-visitor']]);
    const requests = [];
    await visit('', storage, requests);
    assert.match(requests[0].url, /\/art_vault_visit$/);
    assert.equal(requests[0].body.visitor_id, 'existing-visitor');
});

test('invalid count is not displayed as a successful response', async () => {
    const requests = [];
    const counter = await visit('?ignore=1', new Map(), requests, -1);
    assert.match(requests[0].url, /\/art_vault_visitor_count$/);
    assert.equal(counter, 'Besöksräknaren är inte tillgänglig.');
});

test('a failed count request never falls back to registering a visit', async () => {
    const storage = new Map();
    const requests = [];
    const counter = await visit('?ignore=1', storage, requests, null);
    assert.equal(requests.length, 1);
    assert.match(requests[0].url, /\/art_vault_visitor_count$/);
    assert.equal(storage.has('art-vault-visitor'), false);
    assert.equal(counter, 'Besöksräknaren är inte tillgänglig.');
});
