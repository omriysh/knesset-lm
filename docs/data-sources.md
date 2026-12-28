# Data sources

| Source | Used for |
|---|---|
| Knesset OData v4, `https://knesset.gov.il/OdataV4/ParliamentInfo` ([schema](https://knesset.gov.il/OdataV4/ParliamentInfo/$metadata)) | Bills, votes, sessions, documents, positions, factions |
| Open Knesset, `https://backend.oknesset.org` | MK identities and name variants |
| Knesset website | MK photos and personal details |
| gov.il, Wikimedia Commons, Hebrew Wikipedia | Candidate lists, party logos, candidate photos |

Access goes through `src/utils/knesset_db.py`, which uses the shared cached session of `utils/cache.py` (one week; votes one day). Use it for every new Knesset API call.

## Main OData tables

| Table | Contents |
|---|---|
| `KNS_Person`, `KNS_PersonToPosition`, `KNS_Position` | People and every position they held, including faction membership |
| `KNS_Faction` | Factions of each Knesset |
| `KNS_CommitteeSession`, `KNS_DocumentCommitteeSession` | Committee meetings and their protocols |
| `KNS_PlenumSession`, `KNS_DocumentPlenumSession` | Plenum sessions and their protocols |
| `KNS_Bill`, `KNS_BillInitiator`, `KNS_DocumentBill`, `KNS_Status` | Bills, initiators, texts and status |
| `KNS_PlenumVote`, `KNS_PlenumVoteResult` | Plenum votes and how each MK voted |

## Traps

- **OData caps `$top` at 100 without saying so.** Page through results, for example with `odata_all_rows`.
- **oknesset returns `factions: [null]` for every member.** Knesset membership and factions come from `KNS_PersonToPosition`, which also covers ministers and Norwegian-law replacements.
- **An MK has several ids.** The project's `mk_id` is not always the OData person id, and the Knesset website has a third one. Convert with the existing helpers.
- **Names vary** between sources: middle names, nicknames, niqqud, typos in protocols. Use the existing fuzzy matching rather than comparing strings.
- **Party names belong to one Knesset.** The same people may sit under another name in the next one.
- **The APIs are slow and sometimes down.** Server code must fail fast and still show what it has from `knesset.db`.
