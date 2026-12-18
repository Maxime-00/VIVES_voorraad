const exactIPN = /^VIVES-\d{6}$/i;
const pageSize = 25;

async function findParts(api, query) {
    const fetchParts = async (term, exact = false) => {
        const { data } = await api.get('/api/part/', {
            params: {
                ...(exact ? { IPN: term.toUpperCase() } : { search: term }),
                active: true,
                limit: pageSize,
                offset: 0,
            },
        });
        const results = Array.isArray(data) ? data : data?.results;
        return Array.isArray(results) ? results.slice(0, pageSize) : [];
    };

    if (exactIPN.test(query)) {
        return { parts: await fetchParts(query, true), status: 'exact' };
    }

    const [original, expansion] = await Promise.all([
        fetchParts(query),
        api.post('/plugin/vives-ai-search/expand/', { query }, { timeout: 18000 })
            .then(({ data }) => data)
            .catch((error) => ({
                terms: [],
                status: error.response?.status === 429 ? 'limited' : 'unavailable',
            })),
    ]);
    const additional = await Promise.allSettled(expansion.terms.map((term) => fetchParts(term)));
    const candidates = new Map();
    const groups = [original, ...additional.filter((result) => result.status === 'fulfilled')
        .map((result) => result.value)];

    for (const [index, group] of groups.entries()) {
        for (const [position, part] of group.entries()) {
            const score = (index === 0 ? 2 : 1) / (20 + position);
            const previous = candidates.get(part.pk);
            candidates.set(part.pk, { part, score: (previous?.score ?? 0) + score });
        }
    }

    const normalized = query.toLowerCase();
    const isExact = (part) => [part.IPN, part.name].some((value) => value?.toLowerCase() === normalized);
    const parts = [...candidates.values()]
        .sort((a, b) => Number(isExact(b.part)) - Number(isExact(a.part)) || b.score - a.score)
        .slice(0, pageSize)
        .map(({ part }) => part);
    const status = additional.some((result) => result.status === 'rejected') ? 'partial' : expansion.status;
    return { parts, status };
}

const statusMessage = {
    unconfigured: 'AI is not configured. Showing standard search results.',
    unavailable: 'AI is temporarily unavailable. Showing standard search results.',
    limited: 'Too many requests. Showing standard search results.',
    partial: 'Some search requests failed.',
};

function SearchPage({ api, navigate }) {
    const { createElement: h, useState } = window.React;
    const { Alert, Anchor, Button, Group, Stack, Table, Text, TextInput, Title } = window.MantineCore;
    const [query, setQuery] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState(null);
    const [error, setError] = useState('');

    async function submit(event) {
        event.preventDefault();
        if (loading || !query.trim()) return;
        setLoading(true);
        setError('');
        setResult(null);
        try {
            setResult(await findParts(api, query.trim()));
        } catch (requestError) {
            setError([401, 403].includes(requestError.response?.status)
                ? 'You do not have access to parts. Check that you are signed in.'
                : 'InvenTree could not load parts. Try again.');
        } finally {
            setLoading(false);
        }
    }

    return h(Stack, null,
        h(Title, { order: 2 }, 'AI Search'),
        h('form', { onSubmit: submit },
            h(Group, { align: 'end' },
                h(TextInput, {
                    label: 'What part are you looking for?',
                    placeholder: 'For example, a sensor that measures distance',
                    value: query,
                    onChange: (event) => setQuery(event.currentTarget.value),
                    maxLength: 250,
                    required: true,
                    disabled: loading,
                    style: { flex: 1, minWidth: '14rem' },
                }),
                h(Button, { type: 'submit', loading, disabled: !query.trim() }, 'Search'),
            ),
        ),
        loading && h(Text, { role: 'status' }, 'Searching for parts…'),
        error && h(Alert, { color: 'red', role: 'alert' }, error),
        result && statusMessage[result.status] && h(Alert, { role: 'status' }, statusMessage[result.status]),
        result && result.parts.length === 0 && h(Text, { role: 'status' }, 'No parts found.'),
        result && result.parts.length > 0 && h(Table.ScrollContainer, { minWidth: 450 },
            h(Table, { striped: true, highlightOnHover: true },
                h(Table.Thead, null, h(Table.Tr, null,
                    h(Table.Th, null, 'Part'),
                    h(Table.Th, null, 'Part Number'),
                    h(Table.Th, null, 'In Stock'),
                )),
                h(Table.Tbody, null, result.parts.map((part) => {
                    const url = `/part/${Number(part.pk)}/details`;
                    return h(Table.Tr, { key: part.pk },
                        h(Table.Td, null,
                            h(Anchor, {
                                href: `/web${url}`,
                                onClick: (event) => {
                                    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
                                    event.preventDefault();
                                    navigate(url);
                                },
                            }, part.full_name || part.name),
                            part.description && h(Text, { size: 'sm', c: 'dimmed' }, part.description),
                        ),
                        h(Table.Td, null, part.IPN || '—'),
                        h(Table.Td, null, part.in_stock ?? '—'),
                    );
                })),
            ),
        ),
    );
}

export function renderSearch(context) {
    return window.React.createElement(SearchPage, { api: context.api, navigate: context.navigate });
}
