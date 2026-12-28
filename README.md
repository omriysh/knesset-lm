# KnessetLM

KnessetLM, now called "Meorav Yerushalmi", is a privately funded personal project with the goal of using AI tools to make the publicly accessible information regarding Knesset activity better accessible both to humans and to agents. It was originally built ahead of the 2026 Israeli elections, and has been slowly maintained and updated since.
The existing tools allow you to view and search the Knesset protocols, and include an LLM pipeline for analyzing these discussions and building MK profiles. Each AI conclusion in the project makes sure to link the relevant source, and the prompts and tools are visible to all - letting the users judge the output how they see fit.
You can find a running instance over here - **[meorav.com](https://meorav.com)** ("מעורב ירושלמי").

- **Read:** profiles of Knesset members, aggregations of the subjects they deal with and the positions they take, alongside full committee and plenum protocols.
- **Ask your own chatbot:** connect Claude, ChatGPT or any MCP client to `https://meorav.com/mcp`.
- **Build:** a free read-only REST API, documented at [meorav.com/docs](https://meorav.com/docs).

Protocols come from the official Knesset APIs and the project includes an infrastructure for using Google's API or a local model. The AI output displayed on the website was done with Gemini.
Each extracted position keeps a verbatim quote that is checked against the transcript. Bills and votes are fetched live from the Knesset.

## Run it locally

You need Python 3.10 or newer. Clone into a folder of its own, because data is kept in a `Data/` folder next to the repo:

```
mkdir KnessetLM && cd KnessetLM
git clone https://github.com/omriysh/knesset-lm.git
cd knesset-lm
python -m pip install -r requirements-dev.txt
python -m pytest tests -q -m "not network"
python scripts/run_web.py
```

Then open http://localhost:5000.

The database (`Data/knesset.db`) is not in the repo. Without it the tests that need it are skipped and most pages have no content. To get it, download `knessetlm-data.zip` from the [releases page](https://github.com/omriysh/knesset-lm/releases) and unpack it in the outer `KnessetLM/` folder, so that `Data/` sits next to `knesset-lm/`. Unpacked it takes about 2.5 GB. [docs/data-pipeline.md](docs/data-pipeline.md#data-package) says what is in it and how to build the data yourself.

## Find your way around

[AGENTS.md](AGENTS.md) has the code layout and the project's rules, for people and for coding agents. The details are in [docs/](docs):

- [Data pipeline](docs/data-pipeline.md)
- [Data sources](docs/data-sources.md)
- [Search and research tools](docs/search-and-tools.md)
- [Website and public API](docs/web-and-api.md)
- [Research agent](docs/research-agent.md)

## License

[MIT](LICENSE)
