# Data pipeline

`scripts/process_knesset.py --knesset 25` runs the whole refresh. Each step picks up only what is new, and can be run alone:

| Step | Script | Writes (under `Data/`) | Gemini |
|---|---|---|---|
| 1. Download protocols | `process_knesset.py` | `raw_transcriptions/<k>/<committee>/<DD_MM_YYYY>_<meeting_id>.json` | |
| 2. Summarize meetings | `summarize_knesset_batches.py` | `summaries/<k>/<committee>/<stem>.json` | Batch API |
| 3. Build the database | `build_knesset_db.py` | `knesset.db` | |
| 4. MK themes | `summarize_mk_themes_batches.py` | `mk_themes/<k>/<mk_id>.json`, then loaded into the db | Batch API |
| 5. Shared subjects | `group_mk_subjects.py` | `subjects/<k>/subjects.json`, then loaded into the db | interactive |

The JSON files are the source of truth and `knesset.db` can always be rebuilt from them. The full options are in each script's docstring.

**Steps 2, 4 and 5 cost money.** Run them with `--dry-run` first (`process_knesset.py --summaries-dry-run`): it prints an estimate and submits nothing. A full subjects run with Gemini Flash is about $32. Interrupted runs resume without paying twice.

Two more scripts fill the profile pages:

- `build_knesset_roster.py`: factions, MKs and photos of the sitting Knesset, into `knesset_roster/<k>/`. Rerun it when the MKs change.
- `build_candidate_lists.py`: the 26th Knesset candidate lists, into `candidates/26/`. Used by election mode.

## Data package

`knessetlm-data.zip` on the [releases page](https://github.com/omriysh/knesset-lm/releases) has what the site needs to run: `knesset.db`, `raw_transcriptions/<k>/<committee>/*.json` (the protocol reader opens these files), `knesset_roster/<k>/roster.json` and `candidates/<k>/lists.json`. Unpack it next to the repo folder; the paths inside start at `Data/`.

It has no photos, party logos or ballot images, which have licenses of their own, and no summary files, whose topics and opinions are in the database.

`scripts/pack_data.py` builds it from an allowlist (`PACKAGE_FILES`), with the machine's folder names removed from the database. Never add logs, sessions or caches to that list: they hold visitor questions.

## Concepts

- **Topic**: something a meeting discussed.
- **Opinion**: an AI summary of a position a speaker expressed in one meeting, with a verbatim `quote`. Python checks the quote against the transcript (`quote_verified`).
- **Theme** (`mk_themes`): an issue one MK keeps returning to, backed by their opinions.
- **Subject** (`subjects`): an issue shared by several MKs, built from their themes, in an umbrella area.
- **Approach** (`subject_approaches`): one of the positions MKs take on a subject.

## File formats

Transcripts come in two shapes, and code must handle both (`utils/meeting.py`):

```
{"speeches": [{"speaker", "text_he"}], "meeting_id", "date", "committee", "knesset_num"}
{"full_text", "source_url", "meeting_id", ...}
```

Summaries, read only through `summarization/summary_io.py`:

```
{"is_protocol": bool, "topics": [str], "opinions": [{"speaker", "opinion", "quote", "quote_verified"}]}
```

`is_protocol: false` marks a document that turned out not to be a protocol, such as a bill. Search leaves these out.

## `knesset.db`

The schema is in `src/retrieval/knesset_db_store.py`. All Knessets share the tables, told apart by `knesset_num`. `topics`, `opinions`, `speeches`, `mk_themes` and `subjects` each have an FTS5 table.

- **Plenum sessions are meetings** of the committee "מליאת הכנסת", with ids like `p2245272`.
- **`mk_themes.id` is not stable.** Loading the themes gives them new ids, so files refer to a theme as `<mk_id>:<rank>` with a fingerprint of its text (`subjects/theme_refs.py`). After `--target mk_themes`, always run `--target subjects`.
- **Bills and votes are not stored.** They are fetched live.
- A build target that produces no rows is refused, because an upstream change would otherwise empty a table unnoticed.

## Platform

Older plenum protocols are `.doc` files, which are read through Microsoft Word (`pywin32`). Downloading those needs Windows with Word; everything else, including the server, runs on Linux.
