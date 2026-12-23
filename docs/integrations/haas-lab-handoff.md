# The hand-off to a real board on haas-lab

The static site and haas-lab are to link to each other: a sketch goes from this
simulator to a real board there, and a board there opens this simulator on
itself. This is OpenHardware's half (OH-377). haas-lab's is its
`docs/integrations/openhardware-handoff.md`, and the two say the same thing:
**a change to the format is a change in both repositories, with `v` raised.**

## To haas-lab: "Run on a real board"

```
https://haas-lab.com/ide/openhardware?v=1&board=<board>&lang=<lang>#code=<code>
```

| part | what this side sends |
|---|---|
| `v` | `1` |
| `board` | the board's id, the file stem of its `webui/boards/<id>.json`, URL-encoded |
| `lang` | `esp-idf-c` for a sketch that defines `app_main()`, else `arduino` |
| `code` | the sketch as UTF-8, base64url, unpadded: at most 256,000 bytes before encoding, and not blank |

- The sketch is in the fragment because a browser never sends one to a server.
- Which `lang` it can build is haas-lab's to say, and it says so on the page the
  link opens.
- The format's optional `return` is never sent. haas-lab refuses the whole link
  for an address it does not know, and without one uses the address of this
  site written in its own `web/lib/openhardware.ts`, with `?board=`. **That
  address is haas-lab's to change when this site moves.**
- The button is offered only on the boards haas-lab has a chip for: `MAPPED` in
  `webui/static/inpage/handoff.js`, which is haas-lab's table.

## From haas-lab: `?board=<board>`

The site opens with that board picked and drawn. A name it does not have leaves
the default board, and the page says so.

## Where it is loaded

Both are for the static site only: the page `webui/emulator_server.py` serves
does not load `handoff.js`. `tools/build_site.py` adds it, between
`inpage/compile.js` and `emulator.js`. `tests/webui/test_handoff.py` holds this
side's half in a browser on the page that tool writes, and
`tests/webui/test_site_browser.py` holds it on the built site.
