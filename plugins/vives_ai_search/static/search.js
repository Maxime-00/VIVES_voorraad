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
        return Array.isArray(data) ? data.slice(0, pageSize) : data.results;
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
    unconfigured: 'AI is nog niet ingesteld. Je ziet de resultaten van de gewone zoekfunctie.',
    unavailable: 'AI is tijdelijk niet beschikbaar. Je ziet de resultaten van de gewone zoekfunctie.',
    limited: 'Je hebt in korte tijd vaak gezocht. Je ziet nu de gewone zoekresultaten.',
    partial: 'Een deel van de zoekopdrachten is mislukt.',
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
                ? 'Je hebt geen toegang tot de onderdelen. Controleer of je bent ingelogd.'
                : 'InvenTree kon de onderdelen niet ophalen. Probeer opnieuw.');
        } finally {
            setLoading(false);
        }
    }

    return h(Stack, null,
        h(Title, { order: 2 }, 'AI zoeken'),
        h('form', { onSubmit: submit },
            h(Group, { align: 'end' },
                h(TextInput, {
                    label: 'Welk onderdeel zoek je?',
                    placeholder: 'Bijv. een sensor om afstand te meten',
                    value: query,
                    onChange: (event) => setQuery(event.currentTarget.value),
                    maxLength: 250,
                    required: true,
                    disabled: loading,
                    style: { flex: 1, minWidth: '14rem' },
                }),
                h(Button, { type: 'submit', loading, disabled: !query.trim() }, 'Zoeken'),
            ),
        ),
        loading && h(Text, { role: 'status' }, 'Onderdelen zoeken…'),
        error && h(Alert, { color: 'red', role: 'alert' }, error),
        result && statusMessage[result.status] && h(Alert, { role: 'status' }, statusMessage[result.status]),
        result && result.parts.length === 0 && h(Text, { role: 'status' }, 'Geen onderdelen gevonden.'),
        result && result.parts.length > 0 && h(Table.ScrollContainer, { minWidth: 450 },
            h(Table, { striped: true, highlightOnHover: true },
                h(Table.Thead, null, h(Table.Tr, null,
                    h(Table.Th, null, 'Onderdeel'),
                    h(Table.Th, null, 'Artikelnummer'),
                    h(Table.Th, null, 'Op voorraad'),
                )),
                h(Table.Tbody, null, result.parts.map((part) => {
                    const url = `/part/${Number(part.pk)}`;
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
