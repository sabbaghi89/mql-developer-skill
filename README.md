# MQL Developer — A Claude Skill for MQL4 & MQL5

> The most complete Claude skill for building, debugging, and converting
> **MetaTrader Expert Advisors and indicators** — grounded in the **full
> official MQL4 and MQL5 documentation**, so generated code stays accurate and
> low‑bug.

[![Skill](https://img.shields.io/badge/Claude-Skill-6b4fbb)](#installation)
[![MQL4](https://img.shields.io/badge/MQL4-MetaTrader%204-blue)](#)
[![MQL5](https://img.shields.io/badge/MQL5-MetaTrader%205-blue)](#)
[![Docs](https://img.shields.io/badge/pages-4%2C800%2B-green)](#whats-inside)
[![License](https://img.shields.io/badge/license-MIT%20(code)-lightgrey)](LICENSE)

---

## What this is

`mql-developer` is a [Claude Skill](https://docs.claude.com) that turns Claude
into a professional MetaTrader developer. Instead of writing MQL from memory —
where signatures drift between MQL4 and MQL5 and small mistakes cause compile
errors or silent trading bugs — the skill **looks up the exact function
signature, parameters, return value, rules, and notes in the official MetaQuotes
documentation before writing a single line**.

It covers three jobs:

1. **Build** — Expert Advisors (EAs), custom indicators, and scripts in MQL4 or MQL5.
2. **Convert / port** — MQL4 ⇄ MQL5, verifying each API on both sides.
3. **Debug / review** — fix and harden existing EAs and indicators.

For every build request it produces **two deliverables**: the code file(s)
(`.mq4` / `.mq5` / `.mqh`) and a **blog‑style introduction** of the tool, written
in the same language as your request.

---

## Why it produces fewer bugs

- **Grounded in source docs.** The complete MQL4 (≈680 pages) and MQL5
  (≈4,120 pages) references are bundled as searchable text, converted from
  MetaQuotes' own `.chm` help files with signatures, parameter tables, return
  values, **Notes/rules**, and code examples preserved verbatim.
- **Search‑then‑write.** A small script (`scripts/search_docs.py`) finds the
  right page and the skill reads the real signature — no guessing.
- **One language at a time.** The skill confirms MQL4 vs MQL5 first, because the
  two share function names but differ in semantics (handles vs values, positions
  vs orders, request structs, etc.).
- **Production checklist.** Price normalization, stop‑level checks, error
  handling on trade calls, new‑bar guards, and risk‑based lot sizing are part of
  the workflow.

---

## What's inside

```
mql-developer-skill/
├── SKILL.md                     # the skill: workflow + triggering + rules
├── scripts/
│   ├── search_docs.py           # search/extract any doc page on demand
│   └── build_references.py      # regenerate references from your own .chm
├── references/
│   ├── mql4_docs.md             # all MQL4 pages (page-delimited, full text)
│   ├── mql5_docs.md             # all MQL5 pages
│   ├── mql4_docs_index.tsv      # title -> offset (fast extraction)
│   ├── mql5_docs_index.tsv
│   ├── mql4_toc.md              # browsable table of contents
│   ├── mql5_toc.md
│   ├── tool_structure.md        # project conventions (header, includes, structs)
│   └── smc_strategy.md          # SMC/ICT signal blueprint (used only on request)
├── examples/
│   └── EMA_Cross_Ziwox.mq5      # sample EA produced by following the skill
└── dist/
    └── mql-developer.skill      # packaged, ready to install
```

---

## How it works

When the skill triggers, Claude follows `SKILL.md`:

1. **Confirm the language** — MQL4 (MT4) or MQL5 (MT5). It asks if you didn't say.
2. **Apply the project structure** (`references/tool_structure.md`) — the file
   header, the `functions / trades / graphics / strategysignals` include split,
   and the standard `TradeSignal` / `TradeInfo` / `PanelInformation` structs.
3. **Look up the API** in the bundled docs:
   ```bash
   python3 scripts/search_docs.py mql5 "OrderSend trade request"
   python3 scripts/search_docs.py mql4 iMA --show     # print the full page
   ```
4. **Write the code**, then **write a blog intro** in your language.
5. **Run the production checklist** before presenting.

### Search script

```
python3 scripts/search_docs.py <mql4|mql5> "<query>" [--limit N] [--show]
```
`--show` prints the top page's full text (signature, params, return, notes,
example). All pages live in one file per language, so there are no thousands of
loose files to manage.

---

## Installation

### Claude.ai / Claude apps
1. Download `dist/mql-developer.skill`.
2. Go to **Settings → Capabilities** (Skills) and upload the `.skill` file.
3. Start a chat: *"Write an MT5 EA that …"* — the skill triggers automatically.

### Claude Code
Place the unpacked `mql-developer/` folder in your skills directory (e.g.
`~/.claude/skills/mql-developer/`) so `SKILL.md` sits at its root.

---

## Usage examples

```
Build an MT5 EA: 50/200 EMA crossover, 1% risk, 1:2 R:R, one position at a time.
```
```
Convert this MQL4 EA to MQL5. Keep the logic identical and use CTrade.
```
```
What's the exact MQL5 OrderSend signature and the MqlTradeRequest fields?
```
```
Implement an SMC gold London-open EA (HTF bias → liquidity sweep → CHoCH →
FVG → confluence) following the SMC blueprint.
```

A representative output is in [`examples/EMA_Cross_Ziwox.mq5`](examples/EMA_Cross_Ziwox.mq5)
— correct MT5 idioms (indicator handles + `CopyBuffer`, `CTrade`, tick‑value
risk sizing, new‑bar guard), the project header, and the standard structs.

---

## MQL4 → MQL5 conversion (quick reference)

| Area | MQL4 | MQL5 |
|------|------|------|
| Entry | `OrderSend(symbol,cmd,vol,…)` → ticket | fill `MqlTradeRequest` → `OrderSend(req,res)` or `CTrade` |
| Orders vs positions | `OrdersTotal()` + `OrderSelect()` | `PositionsTotal()`/`PositionSelect()`, `OrdersTotal()` (pending), `HistorySelect()` |
| Modify | `OrderModify()` | `PositionModify()` / request‑based |
| Indicators | `iMA(...)` returns value | `iMA(...)` returns a **handle**; read via `CopyBuffer()` |
| Price | `Bid` / `Ask` | `SymbolInfoTick()` / `SymbolInfoDouble(_Symbol,SYMBOL_BID)` |
| Constants | `Point`, `Digits` | `_Point`, `_Digits`, `SymbolInfoInteger()` |
| Events | `OnTick`,`OnInit`,`OnDeinit` | + `OnTrade`,`OnTradeTransaction`,`OnBookEvent` |

The skill verifies every signature against the docs for the chosen language —
this table is a map, not a substitute for the lookup.

---

## Regenerating the references from your own `.chm`

The bundled references were generated from MetaQuotes' official help files. To
rebuild them yourself (e.g. for a newer build, or to keep a fork doc‑free):

```bash
pip install beautifulsoup4
sudo apt-get install libchm-bin            # provides extract_chmLib

python3 scripts/build_references.py \
    --mql4 /path/to/mql4.chm \
    --mql5 /path/to/mql5.chm \
    --out references
```

You can obtain the `.chm` help files from MetaEditor (Help → MQL5/MQL4
Reference) or the MQL site.

---

## Copyright & licensing — read before publishing

- The **original skill code** (SKILL.md workflow, `search_docs.py`,
  `build_references.py`, examples, conventions) is released under the
  [MIT License](LICENSE).
- The **`references/` documentation content is derived from MetaQuotes'
  official MQL4/MQL5 documentation** and remains **© MetaQuotes Ltd.** It is
  included here for convenience.
- **MetaQuotes owns that documentation.** Before publishing this repository
  publicly, consider one of:
  1. Keep the repo **private** (personal use), or
  2. **Remove `references/mql*_docs.md` + `*_index.tsv` + `mql*_toc.md` and
     `dist/mql-developer.skill` from the public repo** and let users run
     `build_references.py` on their own `.chm` (a `.gitignore` for this is
     provided — see `.gitignore.public`).

This repo does not grant any rights to MetaQuotes' material. Use it in line with
MetaQuotes' terms.

---

## Disclaimer

This project generates trading software. Automated trading carries substantial
risk of loss. Nothing here is financial advice. Test every EA on a demo account
and in the Strategy Tester before risking real capital. The authors are not
liable for any trading losses.

---

## Contributing

Issues and PRs welcome for: skill workflow improvements, better search ranking,
additional examples, and conversion edge cases. Please do **not** add new
copyrighted documentation to the public repo — extend `build_references.py`
instead.
