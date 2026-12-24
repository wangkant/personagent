"""persona_agent — the application package.

``Agent`` is configured by one settings record and composed from one mixin per
concern:

- settings   everything the agent is configured with, built once and passed in
- agent      wiring: applies the settings and builds the runtime state
- turns      intake, admission, modes and debounce for one message
- decision   whether to speak, the gate, then the reply
- dm         the one-on-one turn
- llm        model calls: endpoints, retries, fallback, probes
- prompts    how the character talks: one page for every chat, and the answer format
- textproc   pure text: tokenising, sanitising, whitelist validator, splitting,
             the prompt's data frames
- ingestion  links, share cards, images, OCR, vision, with the SSRF guard
- transport  throttling, chunking, typing simulation, sends, conversation LRU
- learning   reaction adjudication and the character's own decisions

Learning is three layers, so recording something and being changed by it are
separate acts:

- evidence   append-only record of what happened; carries no authority
- candidates versioned proposals and the append-only lifecycle that owns them
- promotion  when evidence may grant a candidate authority

Supporting modules, pure logic with no agent state:

- reactions  reaction attribution and adjudicator prompts
- endpoints  which endpoint serves a model name
- connector  platform-neutral inbound event schema and reply sink
- channels   conversation / memory / learning keys derived from an event
- stickers   sticker library: steal -> tag -> persona-fit gates -> feedback
- lineage    which persona-document hashes count as one character
- health     startup / runtime environment checks
- config_env the one way to read a setting out of the environment

Entry points are the `personagent` command (cli.py): init, chat, run,
connect, doctor, learned.
Read-only data ships with the package (paths.resolve_seed_lang_file); everything
the agent learns at runtime goes to <home>/runtime/ (paths.ROOT is the home).
"""

__version__ = "1.7.0"
