<p align="center">
    <img src="./readme/marcus-banner.svg" width="800" alt="Marcus AI - No longer talk about the kind of man that a good man ought to be, but be such.">
</p>

# Marcus AI

An AI mentor for men: direct, wise and deeply human.

> [!WARNING]
> Marcus is an early alpha (0.1.0). Expect breaking changes and rough edges.


## The idea

Most AI assistants are built to please. Marcus is built to help a man grow, and that is not the same thing.

He draws on the stoic discipline of Marcus Aurelius, Carl Jung's understanding of the shadow, the quiet integrity of Atticus Finch and Robert Glover's precision about "Nice Guy" patterns. He talks to you like the most honest friend you could have: briefly and directly, without empty comfort and without moralizing.

A mentor has to see the whole life, not only today's problem. Marcus assumes nothing about you until you tell him, keeps track of what he doesn't know yet (body, health, money, friendships, work, sex, discipline, purpose) and asks about it one area at a time. When you avoid a subject, he names it.


## Long-term memory

A mentor who forgets everything between conversations can't see patterns. The next step for Marcus is long-term memory built on RAG: facts from past conversations are kept as short summaries, and the ones that matter for today's conversation are retrieved and handed to Marcus. He reads them as case notes, not conclusions, and still judges the present from the facts in front of him.

Memory is not part of 0.1.0 yet. Today Marcus knows only what you tell him in the current conversation.


## Quickstart

In an empty folder:

```bash
uv init --bare
uv add git+https://github.com/mrswer/marcus-ai
uv run marcus
```

Then open [localhost:8121](http://localhost:8121). The REST API playground is at [localhost:8121/docs](http://localhost:8121/docs).

On first run Marcus creates the `data/` and `plugins/` folders next to your project.


## Connect a model

Marcus needs a language model to talk. In the UI settings, pick a provider (OpenAI, Anthropic, Gemini, OpenRouter, Ollama or vLLM), enter its key or address and choose the default model.

To talk about your life without sending it to a cloud provider, run a local model through Ollama.


## Make him yours

The public prompt is general on purpose. To give Marcus context about your own life, write it in a private plugin instead of changing the code, so it never ends up in a repository.

Create `plugins/my_marcus/plugin.json`:

```json
{ "name": "My Marcus" }
```

and `plugins/my_marcus/persona.py`:

```python
from marcus.services.agents.default import DefaultAgent


class MyMarcus(DefaultAgent):
    slug = "default"
    system_prompt = DefaultAgent.system_prompt + """

About me: ..."""
```

Turn the plugin on in the Plugins page. It replaces the default Marcus and stays on after a restart. The default prompt itself lives in [src/marcus/services/agents/default.py](./src/marcus/services/agents/default.py).


## Security

On first run Marcus generates a random API key and JWT secret and saves them to `secrets.json` in your project folder. Use the `API_KEY` value to log in:

```bash
cat secrets.json
```

Never share or commit that file. To choose your own values, set `API_KEY` and `JWT_SECRET` in a `config.py` in your project folder.

The server only accepts connections from your own computer, and other websites are not allowed to call its API. To reach Marcus from other devices, set `HOST = "0.0.0.0"` in `config.py`, and do that only on a network you trust. The bundled login page is a simple one, made for personal use, and the connection is not encrypted without an HTTPS proxy.

An admin can install plugins, and a plugin is Python code with full access to your user account. Install only plugins you trust.


## Under the hood

Marcus runs on a small, extensible agent framework: agents, tools and plugins in plain Python, a REST API and a web UI. The `tutorial` plugin is a hands-on tour of how it works.
