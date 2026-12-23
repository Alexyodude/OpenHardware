# haas-lab: from the simulator to a real board, and back

haas-lab.com runs code on boards it has. The static site at
https://sim.haas-lab.com/ and haas-lab link to each other with two links, and
this file is this repository's half of what they say. haas-lab's half is
`docs/integrations/openhardware-handoff.md` in its own repository; a change to
the format is a change in both, with `v` raised.

The code here is `webui/static/inpage/handoff.js`, which is in the static site
only. The page the local server serves has neither link.

## Simulator to real board, version 1

```
https://haas-lab.com/ide/openhardware?v=1&board=<board>&lang=arduino#code=<code>
```

| part | what it is |
|---|---|
| `v` | `1` |
| `board` | the board's name: the stem of its `webui/boards/<name>.json`, URL-encoded |
| `lang` | the language of the code. This page sends `arduino`, which is what its sketches are |
| `#code=` | the source, UTF-8, base64url without padding, in the fragment, which a browser does not send to a server |

The code is at most 256,000 bytes of UTF-8. A sketch over that, and an empty
one, are refused here, by a sentence beside the button.

haas-lab also reads `return`, a page under `https://sim.haas-lab.com/` to come
back to. This page leaves it out, because haas-lab's default is this page on
the same board.

**haas-lab refuses `lang=arduino` today**, and says why: its bench builds
ESP-IDF C with an `app_main()`. The button says so before it is pressed. When
haas-lab's bench builds sketches, the sentence is what changes here
(`OFFER` in `handoff.js`).

## Which boards

The button is offered on a board whose chip is on one of haas-lab's benches:
ESP32-C3, ESP32-C5 and ESP32-S3. The list is `BOARDS` in `handoff.js`, and
`tests/webui/test_handoff.py` holds it to every board here with one of those
chips, so a new one fails that test until haas-lab has it in its table too.
Same chip, different board: haas-lab's page says pin numbers may differ.

## Real board to simulator

```
https://sim.haas-lab.com/?board=<board>
```

The page opens on that board. A name it does not have is named in the notice at
the top, and the page stays on the board it would have opened on.
