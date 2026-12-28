# Search and research tools

## Keyword search only

Protocol search is SQLite FTS5 over `knesset.db`, ranked by bm25. An earlier embedding search was removed on purpose: keyword search is predictable, easy to explain and runs on a small server. The cost is that the caller must choose good Hebrew words.

A query goes through:

1. `retrieval/lemmatize.py`: strips niqqud. The DictaBERT lemmatizer is optional and off.
2. `_expand_match` in `utils/tools.py`: each word becomes a group of its full and defective spellings found in the data (`retrieval/ktiv.py`).
3. FTS5: all words must appear (AND).

Spelling expansion sometimes matches too much: "מילואים" also finds "מלאים".

## The 8 tools

The schemas are in `src/agent/research_agent/tools.py` and the handlers (`handle_*`) in `src/utils/tools.py`.

| Tool | Source |
|---|---|
| `find_mk`, `find_committee`, `find_party` | `knesset.db` and the Knesset APIs |
| `query_protocols`, `get_meeting_attendance` | `knesset.db` |
| `query_bills`, `get_bill`, `query_votes` | OData, live |

`dispatch(registry, name, args)` validates the arguments, runs the handler and returns a `ToolEnvelope(summary, full, metadata, provenance, error)`. The research agent, REST and MCP all use it and differ only in limits (`src/api/tool_arguments.py`). To add a tool, add its handler and its `ToolSpec`, then a REST route in `src/api/routes.py`; MCP picks it up from the registry.

### `query_protocols`

- Searches the scopes in `search_in` (`topics`, `opinions`, `speeches`) separately and returns rows for each.
- An empty query lists instead of searching: `meeting_ids=[X]` with `topics` and `opinions` is that meeting's summary, and with `speeches` its transcript.
- Filters combine with AND; the values inside a list filter combine with OR.
- `mk_id` and `party` mean the author for opinions, the speaker for speeches, and the attendees for topics.
- Only opinions with a verified quote are returned.
- Rows carry a `url` that opens the site's protocol reader at the right speech (`utils/source_links.py`).

## Known limits

- For transcripts stored as `full_text`, the reader's chunk ids can differ from the database's `speech_idx`, so a jump or highlight may miss.
- Attendance is reliable when an MK is listed. A missing name can still be a typo in the protocol.
